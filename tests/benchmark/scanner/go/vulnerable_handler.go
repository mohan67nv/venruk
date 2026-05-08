package main

import (
	"fmt"
	"os/exec"
)

// CC-GO-001 / CC-GO-002 patterns
func handler(userInput string) {
	query := fmt.Sprintf("SELECT * FROM users WHERE id = %s", userInput)
	_ = query
	exec.Command("sh", "-c", "echo "+userInput)
}
