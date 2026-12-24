# Iridescence GTK transparency — Python 3 core.
.PHONY: all test build clean

all: build

test:
	python3 -m unittest discover -s tests -p 'test_*.py' -t .

build:
	python3 build.py

clean:
	rm -rf dist
