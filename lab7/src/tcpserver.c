#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <unistd.h>

#define SADDR struct sockaddr

int main(int argc, char *argv[]) {
  const size_t kSize = sizeof(struct sockaddr_in);
  int lfd, cfd;
  int nread;
  int bufsize, backlog;
  char *buf;
  struct sockaddr_in servaddr;
  struct sockaddr_in cliaddr;

  if (argc < 4) {
    printf("Usage: %s <port> <bufsize> <backlog>\n", argv[0]);
    exit(1);
  }

  int port = atoi(argv[1]);
  bufsize = atoi(argv[2]);
  backlog = atoi(argv[3]);
  if (bufsize <= 0 || backlog <= 0) {
    fprintf(stderr, "bufsize and backlog must be positive\n");
    exit(1);
  }
  buf = malloc(bufsize);
  if (!buf) { perror("malloc"); exit(1); }

  if ((lfd = socket(AF_INET, SOCK_STREAM, 0)) < 0) {
    perror("socket");
    exit(1);
  }

  memset(&servaddr, 0, kSize);
  servaddr.sin_family = AF_INET;
  servaddr.sin_addr.s_addr = htonl(INADDR_ANY);
  servaddr.sin_port = htons(port);

  if (bind(lfd, (SADDR *)&servaddr, kSize) < 0) {
    perror("bind");
    exit(1);
  }

  if (listen(lfd, backlog) < 0) {
    perror("listen");
    exit(1);
  }

  while (1) {
    unsigned int clilen = kSize;

    if ((cfd = accept(lfd, (SADDR *)&cliaddr, &clilen)) < 0) {
      perror("accept");
      exit(1);
    }
    printf("connection established\n");

    while ((nread = read(cfd, buf, bufsize)) > 0) {
      write(1, buf, nread);
    }

    if (nread == -1) {
      perror("read");
      exit(1);
    }
    close(cfd);
  }
}