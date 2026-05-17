.PHONY: build clean test lint

build:
	cd cmd/cli && go build -o ../../bin/iot-sentry .

clean:
	rm -rf bin/

test:
	go test -v ./cmd/cli/...

lint:
	golangci-lint run ./cmd/cli/...