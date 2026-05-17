package main

import (
	"fmt"
	"os"

	"medical-device-iot-anomaly-sentry/cmd/cli/commands"
)

func main() {
	if err := commands.RootCmd.Execute(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}