CC = gcc
.PHONY: all tcp udp clean

all: tcp udp

tcp: tcpserver tcpclient
udp: udpserver udpclient

tcpserver: tcpserver.c
	$(CC) -o $@ $<

tcpclient: tcpclient.c
	$(CC) -o $@ $<

udpserver: udpserver.c
	$(CC) -o $@ $<

udpclient: udpclient.c
	$(CC) -o $@ $<

clean:
	rm -f tcpserver tcpclient udpserver udpclient