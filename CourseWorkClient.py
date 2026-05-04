#!/usr/bin/python
# -*- coding: utf-8 -*-
 
# The modules required
import secrets
import struct
import sys
import socket

from math import ceil

'''
Execute the program with the command: 
python3 CourseWorkTemplate.py <ip> <port> <message> 

The program uses TCP to negotiate used features and receives an identity token and UDP port of the server.
UDP messaging is initiated with "hello" message. Server sends messages with random words, and program replies the words in reverse order.

Used extra features:
 - Encryption
 - Multipart messages
 - Parity checking
''' 

UDP_DATA_FORMAT = '!8s??HH128s'
UDP_BUFFER_SIZE = struct.calcsize(UDP_DATA_FORMAT)

KEY_AMOUNT = 20
KEY_SIZE = 64
 
def send_and_receive_tcp(address, port, message):
    print("You gave arguments: {} {} {}".format(address, port, message))

    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_socket.connect((address, port))

    # Send the message as bytes
    extra_features = " ENC MUL PAR"
    message += extra_features + "\r\n"

    encryption_keys = generate_encryption_keys()
    for key in encryption_keys:
        message += key + "\r\n"
    message += ".\r\n"

    encoded_message = message.encode("utf-8")
    tcp_socket.sendall(encoded_message)

    print("Sent to " + address + ":" + str(port) + ": " + message)

    # Receive data from socket
    buffer_size = 2048
    received_bytes = tcp_socket.recv(buffer_size)
    received_message = received_bytes.decode("utf-8")

    print("Received: " + received_message)

    tcp_socket.close()

    message_lines = received_message.split("\r\n")
    hello_cid_port = message_lines[0].rstrip().split()
    decryption_keys = message_lines[1:KEY_AMOUNT+1]
    
    # Parse CID and UDP port from the message
    cid = hello_cid_port[1]
    UDP_port = int(hello_cid_port[2])
    
    # Continue to UDP messaging.
    send_and_receive_udp(address, UDP_port, cid, encryption_keys, decryption_keys)
    return
 
 
def send_and_receive_udp(address, port, cid, encryption_keys, decryption_keys):
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.connect((address, port))

    initial_message = "Hello from " + cid + "\n"
    content_length = len(initial_message)

    # Encrypt the first message using the first encryption key
    encryption_key = encryption_keys[0]
    decryption_key = decryption_keys[0]
    next_encryption_key = 1
    next_decryption_key = 1
    message = encrypt_message(initial_message, encryption_key)
    encryption_key = encryption_keys[next_encryption_key]
    next_encryption_key += 1

    message = add_parity_bits(message)

    # Pack the message into bytes using format: {CID, ACK, EOM, Data Remaining, Content Length, Content}
    ack = True
    eom = False
    data_remaining = 0
    null_bytes_needed = 128 - len(message)
    padded_message = message.encode("utf-8") + null_bytes_needed * b'\x00'
    Data = struct.pack(UDP_DATA_FORMAT, cid.encode("utf-8"), ack, eom, data_remaining, content_length, padded_message)

    # Send the message as bytes
    udp_socket.sendall(Data)

    print("Sent to " + address + ":" + str(port) + ": " + initial_message.rstrip())

    while True:
        eom = False
        received_raw = ""
        data_remaining = 1
        message_pieces = []
        total_parts = 0
        invalid_parity = False

        print("\nReceiving from " + address + ":" + str(port))
        while data_remaining > 0:
            # Receive data from socket
            received_bytes = udp_socket.recv(UDP_BUFFER_SIZE)

            cid, ack, eom, data_remaining, content_length, content = struct.unpack(UDP_DATA_FORMAT, received_bytes)
            received_raw = content.decode("utf-8").rstrip()
            
            if eom:
                break

            received_encrypted = check_parity_bits(received_raw)
            invalid_parity = (received_encrypted == "INVALID PARITY") or invalid_parity

            if (received_encrypted == "INVALID PARITY" or decryption_key == None):
                received_message_piece = received_encrypted
            else:
                received_message_piece = decrypt_message(received_encrypted, decryption_key)

            message_pieces.append(received_message_piece)
            
            # Select the next decryption key for the next message
            decryption_key = None if next_decryption_key >= len(decryption_keys) else decryption_keys[next_decryption_key]
            next_decryption_key += 1

            if total_parts == 0:
                total_parts = 1 + ceil(data_remaining / 64)
            current_part = len(message_pieces)
            print("Received part " + str(current_part) + "/" + str(total_parts) + ": " + received_message_piece)

        if eom:
            print("EOM received: " + received_raw)
            break

        ack = not invalid_parity
        if ack:
            # Reverse words of the message
            received_message = combine_pieces(message_pieces)
            word_list = received_message.split()
            word_list.reverse()
            message = ' '.join(word_list)

        message_pieces = get_message_pieces(message) if ack else ["Send again"]
        total_parts = len(message_pieces)
        data_remaining = total_size(message_pieces)
        
        print("\nSending to " + address + ":" + str(port))
        for piece in message_pieces:
            content_length = len(piece)

            if (encryption_key != None):
                message = encrypt_message(piece, encryption_key)
                encryption_key = None if next_encryption_key >= len(encryption_keys) else encryption_keys[next_encryption_key]
                next_encryption_key += 1
            else:
                message = piece

            if ack:
                message = add_parity_bits(message)

            # Send the message
            eom = False
            data_remaining -= len(piece)
            null_bytes_needed = 128 - len(message)
            padded_message = message.encode("utf-8") + null_bytes_needed * b'\x00'
            Data = struct.pack(UDP_DATA_FORMAT, cid, ack, eom, data_remaining, content_length, padded_message)
            udp_socket.sendall(Data)

            print("Sent part " + str(total_parts - ceil(data_remaining / 64)) + "/" + str(total_parts) + ": " + piece)  

    udp_socket.close()

    return

def even_parity_bit(character_value):
    n = character_value
    while n > 1:
        n = (n >> 1) ^ (n & 1)
    return n

def add_parity_bits(message):
    result = ""

    for i in range(len(message)):
        character = message[i]
        character_value = ord(character)
        parity_bit = even_parity_bit(character_value)
        character_value = character_value << 1
        character_value += parity_bit
        result += chr(character_value)

    return result

def check_parity_bits(message):
    result = ""

    message = message.rstrip('\x00')

    for character in message:
        character_value = ord(character)
        parity_bit = character_value & 1
        character_value = character_value >> 1
        if parity_bit != even_parity_bit(character_value):
            return "INVALID PARITY"
        result += chr(character_value)

    return result

def generate_encryption_keys():
    # Generates 20 keys, which are 64 byte strings of hexadecimal characters.
    keys = []

    hexadecimals = "0123456789abcdef"

    for i in range(KEY_AMOUNT):
        key = ""
        for j in range(KEY_SIZE):
            key += secrets.choice(hexadecimals)
        keys.append(key)

    return keys

def decrypt_message(message, decryption_key):
    decrypted_message = ""

    length = min(len(message), len(decryption_key))
    for i in range(length):
        message_char_value = ord(message[i])
        key_char_value = ord(decryption_key[i])
        decrypted_message += chr(message_char_value ^ key_char_value)

    return decrypted_message

def encrypt_message(message, encryption_key):
    # Encryption and decryption are the same
    return decrypt_message(message, encryption_key)

def get_message_pieces(message, size = 64):
    pieces = []
    for i in range(0, len(message), size):
        pieces.append(message[i:i+size])
    return pieces

def combine_pieces(pieces):
    return ''.join(pieces)

def total_size(pieces):
    piece_size = 64
    last_piece_size = len(pieces[-1])
    return (len(pieces) - 1) * piece_size + last_piece_size

def main():
    USAGE = 'usage: %s <server address> <server port> <message>' % sys.argv[0]
 
    try:
        # Get the server address, port and message from command line arguments
        server_address = str(sys.argv[1])
        server_tcpport = int(sys.argv[2])
        message = str(sys.argv[3])
    except IndexError:
        print("Index Error")
    except ValueError:
        print("Value Error")
    # Print usage instructions and exit if we didn't get proper arguments
        sys.exit(USAGE)
 
    send_and_receive_tcp(server_address, server_tcpport, message)
 
 
if __name__ == '__main__':
    # Call the main function when this script is executed
    main()
