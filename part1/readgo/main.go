// Reads one JSON text per line and prints what a Go program would hold.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	s := bufio.NewScanner(os.Stdin)
	s.Buffer(make([]byte, 1<<20), 1<<26)
	for s.Scan() {
		var text string
		var v any
		if json.Unmarshal(s.Bytes(), &text) != nil || json.Unmarshal([]byte(text), &v) != nil {
			fmt.Println("ERROR")
			continue
		}
		b, err := json.Marshal(v)
		if err != nil {
			fmt.Println("ERROR")
			continue
		}
		fmt.Println(string(b))
	}
}
