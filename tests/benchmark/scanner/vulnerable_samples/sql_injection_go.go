package main

import "fmt"

func query(user string) {
    // EXPECT: CC-GO-001
    q := fmt.Sprintf("SELECT * FROM users WHERE id=%s", user)
    _ = q
}
