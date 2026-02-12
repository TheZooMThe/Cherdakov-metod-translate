package main

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Println("Usage: go run compiler.go test.py")
		return
	}

	inputFile := os.Args[1]

	content, err := os.ReadFile(inputFile)
	if err != nil {
		fmt.Println("Error reading file:", err)
		return
	}

	code := string(content)

	fmt.Println("Source file loaded successfully.")

	// Проверка незакрытого многострочного комментария
	if strings.Count(code, `"""`)%2 != 0 {
		fmt.Println("Error: Unclosed multiline comment detected.")
		return
	}

	// Удаляем многострочные комментарии
	reMultiline := regexp.MustCompile(`(?s)""".*?"""`)
	code = reMultiline.ReplaceAllString(code, "")

	// Удаляем однострочные комментарии
	reSingle := regexp.MustCompile(`#.*`)
	code = reSingle.ReplaceAllString(code, "")

	scanner := bufio.NewScanner(strings.NewReader(code))
	var cleanedLines []string

	for scanner.Scan() {
		line := scanner.Text()

		// Удаляем пробелы и табы ТОЛЬКО в конце строки
		line = strings.TrimRight(line, " \t")

		// Проверяем, пустая ли строка
		if strings.TrimSpace(line) != "" {
			cleanedLines = append(cleanedLines, line)
		}
	}

	cleanedCode := strings.Join(cleanedLines, "\n")

	ext := filepath.Ext(inputFile)
	name := strings.TrimSuffix(inputFile, ext)
	outputFile := name + "_cleaned" + ext

	err = os.WriteFile(outputFile, []byte(cleanedCode), 0644)
	if err != nil {
		fmt.Println("Error writing output file:", err)
		return
	}

	fmt.Println("Code cleaned successfully.")
	fmt.Println("Output file created:", outputFile)
}
