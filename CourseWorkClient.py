#!/usr/bin/python
# -*- coding: utf-8 -*-
 
# The modules required
import struct
import sys
import socket

'''
Execute the program with the command: 
python3 CourseWorkTemplate.py <ip> <port> <message> 

The program uses TCP to negotiate used features and receives an identity token and UDP port of the server.
UDP messaging is initiated with "hello" message. Server sends messages with random words, and program replies the words in reverse order.

Used extra features:
 - Parity checking 
''' 

UDP_DATA_FORMAT = '!8s??HH128s'
UDP_BUFFER_SIZE = struct.calcsize(UDP_DATA_FORMAT)
 
def send_and_receive_tcp(address, port, message):
    print("You gave arguments: {} {} {}".format(address, port, message))

    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_socket.connect((address, port))

    # Send the message as bytes
    extra_features = " PAR"
    message += extra_features
    encoded_message = (message + "\r\n").encode("utf-8")
    tcp_socket.sendall(encoded_message)

    print("Sent to " + address + ":" + str(port) + ": " + message)

    # Receive data from socket
    buffer_size = 1024
    received_bytes = tcp_socket.recv(buffer_size)
    received_message = received_bytes.decode("utf-8")

    print("Received: " + received_message)

    tcp_socket.close()
    
    # Parse CID and UDP port from the message
    hello_cid_port = received_message.rstrip().split()
    cid = hello_cid_port[1]
    UDP_port = int(hello_cid_port[2])
    
    # Continue to UDP messaging.
    send_and_receive_udp(address, UDP_port, cid)
    return
 
 
def send_and_receive_udp(address, port, cid):
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.connect((address, port))

    initial_message = "Hello from " + cid + "\n"

    message = add_parity_bits(initial_message)

    # Send the message as bytes
    ack = True
    eom = False
    data_remaining = 0
    content_length = len(message)
    null_bytes_needed = 128 - len(message)
    padded_message = message.encode("utf-8") + null_bytes_needed * b'\x00'
    Data = struct.pack(UDP_DATA_FORMAT, cid.encode("utf-8"), ack, eom, data_remaining, content_length, padded_message)
    udp_socket.sendall(Data)

    print("Sent to " + address + ":" + str(port) + ": " + initial_message)

    while True:
        # Receive data from socket
        received_bytes = udp_socket.recv(UDP_BUFFER_SIZE)

        # Unpack the message and check parity bits
        cid, ack, eom, data_remaining, content_length, content = struct.unpack(UDP_DATA_FORMAT, received_bytes)
        received_raw = content.decode("utf-8").rstrip()
        received_message = check_parity_bits(received_raw)

        if eom:
            print("Received: " + received_raw)
            break

        print("Received: " + received_message)

        ack = True
        if received_message != "INVALID PARITY":
            # Reverse words of the message
            word_list = received_message.split()
            word_list.reverse()
            message = ' '.join(word_list)
        else:
            message = "Send again"
            ack = False
        content_length = len(message)

        message_without_parity = message
        if message != "Send again":
            message = add_parity_bits(message)

        # Send the reversed message
        eom = False
        data_remaining = 0
        null_bytes_needed = 128 - len(message)
        padded_message = message.encode("utf-8") + null_bytes_needed * b'\x00'
        Data = struct.pack(UDP_DATA_FORMAT, cid, ack, eom, data_remaining, content_length, padded_message)
        udp_socket.sendall(Data)

        print("Sent to " + address + ":" + str(port) + ": " + message_without_parity + "\n")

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
