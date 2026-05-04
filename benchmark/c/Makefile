CC      = clang
CFLAGS  = -O2 -march=native -ffast-math -Wall -Wextra
LDFLAGS = -lm

TARGET  = benchmark
SRCS    = benchmark.c algorithms.c
OBJS    = $(SRCS:.c=.o)

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

%.o: %.c
	$(CC) $(CFLAGS) -c -o $@ $<

clean:
	rm -f $(OBJS) $(TARGET)
