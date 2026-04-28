#!/usr/bin/python
# -*- coding: utf-8 -*-
 
# The modules required
import struct
import sys
import socket

'''
This is a template that can be used in order to get started. 
It takes 3 commandline arguments and calls function send_and_receive_tcp.
in haapa7 you can execute this file with the command: 
python3 CourseWorkTemplate.py <ip> <port> <message> 

Functions send_and_receive_tcp contains some comments.
If you implement what the comments ask for you should be able to create 
a functioning TCP part of the course work with little hassle.  

''' 

UDP_DATA_FORMAT = '!8s??HH128s'
UDP_BUFFER_SIZE = struct.calcsize(UDP_DATA_FORMAT)
 
def send_and_receive_tcp(address, port, message):
    print("You gave arguments: {} {} {}".format(address, port, message))

    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_socket.connect((address, port))

    # Send the message as bytes
    encoded_message = add_carriage_return(message).encode("utf-8")
    tcp_socket.sendall(encoded_message)

    print("Sent to " + address + ":" + str(port) + ": " + message)

    # Receive data from socket
    buffer_size = 1024
    received_bytes = tcp_socket.recv(buffer_size)
    received_message = received_bytes.decode("utf-8")

    print("Received: " + received_message)

    tcp_socket.close()
    
    # Parse CID and UDP port from the message
    hello_cid_port = received_message.split()
    cid = hello_cid_port[1]
    UDP_port = int(hello_cid_port[2].rstrip())
    
    # Continue to UDP messaging.
    send_and_receive_udp(address, UDP_port, cid)
    return
 
 
def send_and_receive_udp(address, port, cid):
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.connect((address, port))

    initial_message = add_carriage_return("Hello from " + cid)

    # Send the message as bytes
    ack = True
    eom = False
    data_remaining = 0
    content_length = len(initial_message)
    Data = struct.pack(UDP_DATA_FORMAT, cid.encode("utf-8"), ack, eom, data_remaining, content_length, initial_message.encode("utf-8"))
    udp_socket.sendall(Data)

    print("Sent to " + address + ":" + str(port) + ": " + initial_message)

    while True:
        # Receive data from socket
        received_bytes = udp_socket.recv(UDP_BUFFER_SIZE)

        cid, ack, eom, data_remaining, content_length, content = struct.unpack(UDP_DATA_FORMAT, received_bytes)
        received_message = content.decode("utf-8").rstrip()

        print("Received: " + received_message)

        if eom:
            break

        # Reverse words of the message
        word_list = received_message.split()
        word_list.reverse()
        reversed_message = add_carriage_return(' '.join(word_list))

        # Send the reversed message
        ack = True
        eom = False
        data_remaining = 0
        content_length = len(reversed_message)
        Data = struct.pack(UDP_DATA_FORMAT, cid, ack, eom, data_remaining, content_length, reversed_message.encode("utf-8"))
        udp_socket.sendall(Data)

        print("Sent to " + address + ":" + str(port) + ": " + reversed_message)

    udp_socket.close()

    return

def add_carriage_return(message):
    message = message.rstrip()
    return message + "\r\n"
 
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
