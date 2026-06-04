import sys
from dataclasses import dataclass

KEYWORDS = {
    "int", "bool", "double", "float", "char", "long",
    "return", "if", "else", "for", "while",
    "static_cast",
    "include", "using", "namespace"
}

KNOWN_IDENTIFIERS = {
    "main",
    "x",
    "i",
    "iostream",
    "std",
    "cout"
}

OPERATORS = {
    "+", "-", "*", "/", "%", "=", "==", "!=", "<", ">", "<=", ">=",
    "&&", "||", "!", "++", "--",
    "+=", "-=", "*=", "/=", "%=",
    "<<", ">>",
}

DELIMITERS = {
    "(", ")", "{", "}", "[", "]",
    ";", ",", ".", ":", "#",
}

KNOWN_CONSTANTS = {"0", "5", "10"}
USED_CONSTANTS = set()

ALLOWED_BEFORE_NUMBER = {
    None,
    "OPERATOR",
    "DELIMITER",
    "KEYWORD"
}


@dataclass
class Token:
    type: str
    value: str
    line: int
    column: int


class Lexer:
    def __init__(self, code: str):
        self.code = code
        self.tokens = []
        self.errors = []
        self.last_token_type = None

    def tokenize(self):
        code = self.code
        i = 0
        n = len(code)
        line = 1
        column = 1

        while i < n:
            c = code[i]

            if c.isspace():

                if c == '\n':
                    line += 1
                    column = 1
                else:
                    column += 1

                i += 1
                continue

            # ---------- STRING ----------
            if c == '"':
                j = i + 1
                value = '"'

                while j < n:
                    if code[j] == '\n':
                        self.errors.append(f"Незакрытая строка на позиции {i}")
                        break

                    if code[j] == '\\' and j + 1 < n:
                        value += code[j:j+2]
                        j += 2
                        continue

                    if code[j] == '"':
                        value += '"'
                        j += 1
                        break

                    value += code[j]
                    j += 1
                length = j - i
                self.tokens.append(Token("STRING", value, line, column))
                self.last_token_type = "STRING"
                i = j
                column += length
                continue

            # ---------- CHAR ----------
            if c == "'":
                j = i + 1
                value = "'"
                closed = False

                if j < n and code[j] == '\\' and j + 1 < n:
                    value += code[j:j+2]
                    j += 2
                elif j < n:
                    value += code[j]
                    j += 1

                if j < n and code[j] == "'":
                    value += "'"
                    j += 1
                    closed = True

                if not closed:
                    self.errors.append(f"Незакрытый символ на позиции {i}")
                length = j - i

                self.tokens.append(Token("CHAR", value, line, column))
                self.last_token_type = "CHAR"
                i = j
                column += length
                continue

            # ---------- SCOPE OPERATOR ----------

            if code[i:i+2] == "::":

                self.tokens.append(
                    Token("OPERATOR", "::", line, column)
                )

                self.last_token_type = "OPERATOR"

                i += 2
                column += 2

                continue


            # ---------- OPERATORS ----------

            two = code[i:i+2]

            if two in OPERATORS:

                self.tokens.append(
                    Token("OPERATOR", two, line, column)
                )

                self.last_token_type = "OPERATOR"

                i += 2
                column += 2

                continue

            if c in OPERATORS:

                self.tokens.append(
                    Token("OPERATOR", c, line, column)
                )

                self.last_token_type = "OPERATOR"

                i += 1
                column += 1

                continue

            # ---------- DOT ----------
            if c == '.':
                j = i
                count = 0

                while j < n and code[j] == '.':
                    count += 1
                    j += 1

                if count > 1:
                    self.errors.append(f"Некорректная последовательность '.' на позиции {i}")
                length = j - i
                for _ in range(count):
                    self.tokens.append(Token("DELIMITER", c, line, column))
                    self.last_token_type = "DELIMITER"

                i = j
                column += length
                continue

            # ---------- NUMBER ----------
            if c.isdigit():
                start = i
                j = i

                while j < n and code[j].isdigit():
                    j += 1

                value = code[start:j]

                if self.last_token_type not in ALLOWED_BEFORE_NUMBER:
                    self.errors.append(
                        f"Число '{value}' в недопустимом месте на позиции {start}"
                    )
                    length = j - i
                    self.tokens.append(Token("ERROR_CONST", value, line, column))
                    self.last_token_type = "ERROR_CONST"
                    i = j
                    column += length
                    continue

                if j < n and code[j].isalpha():
                    self.errors.append(
                        f"Число '{value}' в недопустимом контексте на позиции {start}"
                    )
                    length = j - i
                    self.tokens.append(Token("ERROR_CONST", value, line, column))
                    self.last_token_type = "ERROR_CONST"
                    i = j
                    column += length
                    continue

                if value not in KNOWN_CONSTANTS:
                    self.errors.append(
                        f"Константа '{value}' не разрешена (только {KNOWN_CONSTANTS})"
                    )
                    length = j - i
                    self.tokens.append(Token("ERROR_CONST", value, line, column))
                    self.last_token_type = "ERROR_CONST"
                    i = j
                    column += length
                    continue

               
                if value in USED_CONSTANTS:
                    self.errors.append(f"Константа '{value}' уже использовалась")

                USED_CONSTANTS.add(value)
                length = j - i
                self.tokens.append(Token("CONSTANT_INT", value, line, column))
                self.last_token_type = "CONSTANT_INT"
                i = j
                column += length
                continue

            # ---------- IDENTIFIER / KEYWORD ----------
            if c.isalpha() or c == "_":
                j = i
                while j < n and (code[j].isalnum() or code[j] == "_"):
                    j += 1

                value = code[i:j]
                length = j - i
                if value[0].isdigit():
                    self.errors.append(
                        f"Недопустимый идентификатор '{value}' на позиции {i}"
                    )
                    length = j - i
                    self.tokens.append(Token("ERROR_ID", value, line, column))
                    self.last_token_type = "ERROR_ID"
                    i = j
                    column += length
                    continue

                if value in KEYWORDS:
                    self.tokens.append(Token("KEYWORD", value, line, column))
                    self.last_token_type = "KEYWORD"

                elif value in KNOWN_IDENTIFIERS:
                    self.tokens.append(Token("IDENTIFIER", value, line, column))
                    self.last_token_type = "IDENTIFIER"

                else:
                    self.errors.append(
                        f"Недопустимый идентификатор '{value}' на позиции {i}"
                    )
                    
                    self.tokens.append(Token("ERROR_ID", value, line, column))
                    self.last_token_type = "ERROR_ID"

                i = j
                column += length
                continue

            # ---------- DELIMITERS ----------
            if c in DELIMITERS:
                self.tokens.append(Token("DELIMITER", c, line, column))
                self.last_token_type = "DELIMITER"
                i += 1
                column += 1
                continue

            # ---------- UNKNOWN ----------
            self.errors.append(f"Неизвестный символ '{c}' на позиции {i}")
            i += 1

    def print_table(self):
        print("\nЛексема | Тип")
        print("--------+----------------")
        for t in self.tokens:
            print(f"{t.value:<15} | {t.type}")

    def run(self):
        self.tokenize()
        self.print_table()

        print(f"\nТокенов: {len(self.tokens)}")

        if self.errors:
            print("\nОшибки:")
            for e in self.errors:
                print(" -", e)
        else:
            print("\nОшибок не найдено")


def main():
    if len(sys.argv) != 2:
        print("Использование: python lexer.py file.cpp")
        return

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        code = f.read()

    lexer = Lexer(code)
    lexer.run()


if __name__ == "__main__":
    main()