from __future__ import annotations
from lexer import Lexer
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# =========================================================
# НАСТРОЙКИ ГРАММАТИКИ
# =========================================================

TYPE_KEYWORDS = {
    "int",
    "double",
    "float",
    "bool",
    "char",
    "void",
    "long",
    "short",
    "string",
}

DECLARATION_START_KEYWORDS = {
    "int",
    "double",
    "float",
    "bool",
    "char",
    "void",
    "long",
    "short",
    "const",
    "string",
}

ASSIGNMENT_OPERATORS = {
    "=",
    "+=",
    "-=",
    "*=",
    "/=",
    "%=",
}

BINARY_PRECEDENCE = {
    "||": 1,
    "&&": 2,
    "==": 3,
    "!=": 3,
    "<": 4,
    "<=": 4,
    ">": 4,
    ">=": 4,
    "<<": 5,
    ">>": 5,
    "+": 6,
    "-": 6,
    "*": 7,
    "/": 7,
    "%": 7,
}


# =========================================================
# TOKEN
# =========================================================

@dataclass
class Token:
    type: str
    value: str
    line: int
    column: int


# =========================================================
# AST NODE
# =========================================================

@dataclass
class ASTNode:
    kind: str
    fields: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self):

        def convert(value):
            if isinstance(value, ASTNode):
                return value.to_dict()

            if isinstance(value, list):
                return [convert(v) for v in value]

            return value

        return {
            "kind": self.kind,
            **{
                k: convert(v)
                for k, v in self.fields.items()
            }
        }


# =========================================================
# PARSER ERROR
# =========================================================

@dataclass
class ParserError(Exception):
    message: str
    line: int
    column: int
    expected: str
    found: str

    def __str__(self):

        if self.line == 0:
            location = "конец файла"
        else:
            location = f"строка {self.line}, столбец {self.column}"

        return (
            f"\nСИНТАКСИЧЕСКАЯ ОШИБКА\n"
            f"-----------------------------------\n"
            f"Описание : {self.message}\n"
            f"Позиция  : {location}\n"
            f"Ожидалось: {self.expected}\n"
            f"Найдено  : {self.found}\n"
        )


# =========================================================
# PARSER
# =========================================================

class Parser:

    def __init__(self, tokens: List[Token]):

        self.tokens = tokens
        self.pos = 0

    # =====================================================
    # БАЗОВЫЕ ОПЕРАЦИИ
    # =====================================================

    def current(self) -> Optional[Token]:

        if self.pos >= len(self.tokens):
            return None

        return self.tokens[self.pos]

    def peek(self, offset=1) -> Optional[Token]:

        idx = self.pos + offset

        if idx >= len(self.tokens):
            return None

        return self.tokens[idx]

    def at_end(self):

        return self.pos >= len(self.tokens)

    def token_repr(self, token):

        if token is None:
            return "EOF"

        return f"({token.type}, '{token.value}')"

    def error(self, message, expected):

        token = self.current()

        if token is None:
            return ParserError(
                message,
                0,
                0,
                expected,
                "EOF"
            )

        return ParserError(
            message,
            token.line,
            token.column,
            expected,
            self.token_repr(token)
        )

    def match(self, token_type=None, value=None):

        token = self.current()

        if token is None:
            return None

        if token_type is not None and token.type != token_type:
            return None

        if value is not None and token.value != value:
            return None

        self.pos += 1

        return token

    def check(self, token_type=None, value=None):

        token = self.current()

        if token is None:
            return False

        if token_type is not None and token.type != token_type:
            return False

        if value is not None and token.value != value:
            return False

        return True

    def expect(self, token_type, value=None, expected=None):

        token = self.match(token_type, value)

        if token is None:

            expected_text = expected

            if expected_text is None:

                if value is not None:
                    expected_text = f"{token_type} '{value}'"
                else:
                    expected_text = token_type

            raise self.error(
                "нарушена структура программы",
                expected_text
            )

        return token

    def check_value(self, value):

        token = self.current()

        return token is not None and token.value == value

    def expect_value(self, value, expected=None):

        token = self.current()

        if token is None or token.value != value:

            raise self.error(
                "отсутствует обязательная лексема",
                expected or value
            )

        self.pos += 1

        return token

    # =====================================================
    # PROGRAM
    # =====================================================

    def parse(self):

        functions = []

        while not self.at_end():

            # ==========================================
            # ПРОПУСК #include <...>
            # ==========================================

            if self.check("DELIMITER", "#"):

                self.pos += 1

                if self.check("KEYWORD", "include"):
                    self.pos += 1

                # <
                if self.current():
                    self.pos += 1

                # iostream
                if self.current():
                    self.pos += 1

                # >
                if self.current():
                    self.pos += 1

                continue

            functions.append(
                self.parse_function_definition()
            )

        return ASTNode(
            "Program",
            {
                "functions": functions
            }
        )

    # =====================================================
    # INCLUDE
    # =====================================================

    def parse_include(self):

        directive = self.expect(
            "PREPROCESSOR",
            expected="#include"
        )

        return ASTNode(
            "IncludeDirective",
            {
                "value": directive.value
            }
        )

    # =====================================================
    # FUNCTION
    # =====================================================

    def parse_function_definition(self):

        return_type = self.parse_type()

        name = self.expect(
            "IDENTIFIER",
            expected="имя функции"
        ).value

        self.expect_value(
            "(",
            "открывающая скобка '('"
        )

        params = self.parse_parameter_list()

        self.expect_value(
            ")",
            "закрывающая скобка ')'"
        )

        body = self.parse_block()

        return ASTNode(
            "FunctionDecl",
            {
                "return_type": return_type,
                "name": name,
                "params": params,
                "body": body
            }
        )

    def parse_parameter_list(self):

        params = []

        if self.check_value(")"):
            return params

        while True:

            param_type = self.parse_type()

            name = self.expect(
                "IDENTIFIER",
                expected="имя параметра"
            ).value

            params.append(
                ASTNode(
                    "Param",
                    {
                        "type": param_type,
                        "name": name
                    }
                )
            )

            if not self.match("DELIMITER", ","):
                break

        return params

    # =====================================================
    # TYPE
    # =====================================================

    def parse_type(self):

        is_const = bool(
            self.match("KEYWORD", "const")
        )

        name = ""

        if self.match("KEYWORD", "long"):

            if self.match("KEYWORD", "long"):
                name = "long long"
            else:
                name = "long"

        elif (
            self.check("KEYWORD")
            and self.current().value in TYPE_KEYWORDS
        ):

            name = self.current().value
            self.pos += 1

        elif (
            self.check("IDENTIFIER", "std")
            and self.peek() is not None
            and self.peek().value == "::"
        ):

            self.expect("IDENTIFIER", "std")
            self.expect("OPERATOR", "::")

            type_name = self.expect(
                "IDENTIFIER",
                expected="тип std"
            ).value

            name = f"std::{type_name}"

        else:

            raise self.error(
                "ожидался тип данных",
                "int/double/bool/char/void/std::string"
            )

        is_reference = bool(
            self.match("OPERATOR", "&")
        )

        rendered = name

        if is_const:
            rendered = "const " + rendered

        if is_reference:
            rendered += "&"

        return ASTNode(
            "Type",
            {
                "name": rendered,
                "base": name,
                "const": is_const,
                "reference": is_reference
            }
        )

    # =====================================================
    # BLOCK
    # =====================================================

    def parse_block(self):

        self.expect_value(
            "{",
            "открывающая фигурная скобка '{'"
        )

        statements = []

        while not self.check_value("}"):

            if self.at_end():

                raise self.error(
                    "незакрытый блок",
                    "'}'"
                )

            statements.append(
                self.parse_statement()
            )

        self.expect_value(
            "}",
            "закрывающая фигурная скобка '}'"
        )

        return ASTNode(
            "BlockStmt",
            {
                "statements": statements
            }
        )

    # =====================================================
    # STATEMENTS
    # =====================================================

    def parse_statement(self):

        token = self.current()

        if token is None:

            raise self.error(
                "ожидался оператор",
                "statement"
            )

        if token.value == "{":
            return self.parse_block()

        if token.type == "KEYWORD":

            if token.value == "if":
                return self.parse_if_stmt()

            if token.value == "while":
                return self.parse_while_stmt()

            if token.value == "for":
                return self.parse_for_stmt()

            if token.value == "return":
                return self.parse_return_stmt()

        if self.is_declaration_start():
            return self.parse_var_decl_stmt(True)

        expr = self.parse_expression()

        self.expect_value(
            ";",
            "точка с запятой ';'"
        )

        return ASTNode(
            "ExprStmt",
            {
                "expr": expr
            }
        )

    # =====================================================
    # IF
    # =====================================================

    def parse_if_stmt(self):

        self.expect("KEYWORD", "if")

        self.expect_value(
            "(",
            "'(' после if"
        )

        condition = self.parse_expression()

        self.expect_value(
            ")",
            "')' после условия if"
        )

        then_branch = self.parse_statement()

        else_branch = None

        if self.match("KEYWORD", "else"):
            else_branch = self.parse_statement()

        return ASTNode(
            "IfStmt",
            {
                "condition": condition,
                "then": then_branch,
                "else": else_branch
            }
        )

    # =====================================================
    # WHILE
    # =====================================================

    def parse_while_stmt(self):

        self.expect("KEYWORD", "while")

        self.expect_value(
            "(",
            "'(' после while"
        )

        condition = self.parse_expression()

        self.expect_value(
            ")",
            "')' после условия while"
        )

        body = self.parse_statement()

        return ASTNode(
            "WhileStmt",
            {
                "condition": condition,
                "body": body
            }
        )

    # =====================================================
    # FOR
    # =====================================================

    def parse_for_stmt(self):

        self.expect("KEYWORD", "for")

        self.expect_value(
            "(",
            "'(' после for"
        )

        if self.is_declaration_start():

            init = self.parse_var_decl_stmt(False)

        elif not self.check_value(";"):

            init = self.parse_expression()

        else:
            init = None

        self.expect_value(
            ";",
            "';' после init"
        )

        condition = None

        if not self.check_value(";"):
            condition = self.parse_expression()

        self.expect_value(
            ";",
            "';' после condition"
        )

        update = None

        if not self.check_value(")"):
            update = self.parse_expression()

        self.expect_value(
            ")",
            "')' после for"
        )

        body = self.parse_statement()

        return ASTNode(
            "ForStmt",
            {
                "init": init,
                "condition": condition,
                "update": update,
                "body": body
            }
        )

    # =====================================================
    # RETURN
    # =====================================================

    def parse_return_stmt(self):

        self.expect("KEYWORD", "return")

        expr = None

        if not self.check_value(";"):
            expr = self.parse_expression()

        self.expect_value(
            ";",
            "';' после return"
        )

        return ASTNode(
            "ReturnStmt",
            {
                "expr": expr
            }
        )

    # =====================================================
    # VAR DECL
    # =====================================================

    def parse_var_decl_stmt(self, require_semicolon=True):

        var_type = self.parse_type()

        declarations = []

        while True:

            name_token = self.expect(
                "IDENTIFIER",
                expected="имя переменной"
            )

            init = None

            if self.match("OPERATOR", "="):
                init = self.parse_expression()

            declarations.append(
                ASTNode(
                    "VarDecl",
                    {
                        "type": var_type,
                        "name": name_token.value,
                        "init": init
                    }
                )
            )

            if not self.match("DELIMITER", ","):
                break

        if require_semicolon:

            self.expect_value(
                ";",
                "';' после объявления"
            )

        return ASTNode(
            "VarDeclStmt",
            {
                "declarations": declarations
            }
        )

    def is_declaration_start(self):

        token = self.current()

        if token is None:
            return False

        if (
            token.type == "KEYWORD"
            and token.value in DECLARATION_START_KEYWORDS
        ):
            return True

        return False

    # =====================================================
    # EXPRESSIONS
    # =====================================================

    def parse_expression(self):

        return self.parse_assignment()

    def parse_assignment(self):

        left = self.parse_binary_expression(1)

        token = self.current()

        if (
            token is not None
            and token.type == "OPERATOR"
            and token.value in ASSIGNMENT_OPERATORS
        ):

            op = token.value

            self.pos += 1

            right = self.parse_assignment()

            return ASTNode(
                "AssignExpr",
                {
                    "operator": op,
                    "left": left,
                    "right": right
                }
            )

        return left

    def parse_binary_expression(self, min_precedence):

        left = self.parse_unary()

        while True:

            token = self.current()

            if (
                token is None
                or token.type != "OPERATOR"
                or token.value not in BINARY_PRECEDENCE
            ):
                break

            precedence = BINARY_PRECEDENCE[token.value]

            if precedence < min_precedence:
                break

            op = token.value

            self.pos += 1

            right = self.parse_binary_expression(
                precedence + 1
            )

            left = ASTNode(
                "BinaryExpr",
                {
                    "operator": op,
                    "left": left,
                    "right": right
                }
            )

        return left

    # =====================================================
    # UNARY
    # =====================================================

    def parse_unary(self):

        token = self.current()

        if (
            token is not None
            and token.type == "OPERATOR"
            and token.value in {
                "!",
                "++",
                "--",
                "+",
                "-"
            }
        ):

            op = token.value

            self.pos += 1

            operand = self.parse_unary()

            return ASTNode(
                "UnaryExpr",
                {
                    "operator": op,
                    "prefix": True,
                    "operand": operand
                }
            )

        return self.parse_postfix()

    # =====================================================
    # POSTFIX
    # =====================================================

    def parse_postfix(self):

        expr = self.parse_primary()

        while True:

            if self.match("DELIMITER", "("):

                args = self.parse_argument_list()

                self.expect_value(
                    ")",
                    "')' после аргументов"
                )

                expr = ASTNode(
                    "CallExpr",
                    {
                        "callee": expr,
                        "args": args
                    }
                )

                continue

            if self.match("OPERATOR", "."):

                member = self.expect(
                    "IDENTIFIER",
                    expected="поле/метод"
                ).value

                expr = ASTNode(
                    "MemberExpr",
                    {
                        "object": expr,
                        "member": member
                    }
                )

                continue

            if self.match("OPERATOR", "++"):

                expr = ASTNode(
                    "UnaryExpr",
                    {
                        "operator": "++",
                        "prefix": False,
                        "operand": expr
                    }
                )

                continue

            break

        return expr

    # =====================================================
    # ARGUMENTS
    # =====================================================

    def parse_argument_list(self):

        args = []

        if self.check_value(")"):
            return args

        while True:

            args.append(
                self.parse_expression()
            )

            if not self.match("DELIMITER", ","):
                break

        return args

    # =====================================================
    # PRIMARY
    # =====================================================

    def parse_primary(self):

        token = self.current()

        if token is None:

            raise self.error(
                "неожиданный конец выражения",
                "expression"
            )

        if token.type in {"CONSTANT_INT", "CONSTANT_FLOAT", "CONSTANT_BOOL", "CHAR", "STRING"}:
            self.pos += 1
            return ASTNode(
                "LiteralExpr",
                {
                    "literal_type": token.type,
                    "value": token.value
                }
            )

        if token.type == "IDENTIFIER":

            name = token.value

            self.pos += 1

            if self.match("OPERATOR", "::"):

                part = self.expect(
                    "IDENTIFIER",
                    expected="идентификатор после ::"
                ).value

                name = f"{name}::{part}"

            return ASTNode(
                "IdentifierExpr",
                {
                    "name": name
                }
            )

        if self.match("DELIMITER", "("):

            expr = self.parse_expression()

            self.expect_value(
                ")",
                "закрывающая скобка ')'"
            )

            return ASTNode(
                "ParenExpr",
                {
                    "expr": expr
                }
            )

        raise self.error(
            "неожиданный токен в выражении",
            "identifier/literal/expression"
        )


# =========================================================
# AST FORMATTER
# =========================================================

def format_ast(node):

    lines = []

    def render_value(value, prefix, connector, label=None):

        label_prefix = ""

        if label:
            label_prefix = f"{label}: "

        if isinstance(value, ASTNode):

            lines.append(
                f"{prefix}{connector}{label_prefix}{value.kind}"
            )

            render_fields(
                value,
                prefix + (
                    "    "
                    if connector == "└── "
                    else "│   "
                )
            )

        elif isinstance(value, list):

            lines.append(
                f"{prefix}{connector}{label or 'items'}"
            )

            child_prefix = prefix + (
                "    "
                if connector == "└── "
                else "│   "
            )

            for idx, item in enumerate(value):

                child_connector = (
                    "└── "
                    if idx == len(value) - 1
                    else "├── "
                )

                render_value(
                    item,
                    child_prefix,
                    child_connector
                )

        else:

            lines.append(
                f"{prefix}{connector}{label_prefix}{value}"
            )

    def render_fields(node, prefix):

        items = list(node.fields.items())

        for idx, (field_name, field_value) in enumerate(items):

            connector = (
                "└── "
                if idx == len(items) - 1
                else "├── "
            )

            render_value(
                field_value,
                prefix,
                connector,
                field_name
            )

    lines.append(node.kind)

    render_fields(node, "")

    return "\n".join(lines)


# =========================================================
# ЗАПУСК
# =========================================================

def run_parser(tokens):

    parser = Parser(tokens)

    return parser.parse()


# =========================================================
# EXAMPLE
# =========================================================


if __name__ == "__main__":

    try:

        # ==========================================
        # ЧТЕНИЕ ФАЙЛА
        # ==========================================

        with open("lab2.cpp", "r", encoding="utf-8") as f:
            source_code = f.read()

        print("ИСХОДНЫЙ КОД:\n")
        print(source_code)

        # ==========================================
        # ЛЕКСИЧЕСКИЙ АНАЛИЗ
        # ==========================================

        lexer = Lexer(source_code)

        lexer.tokenize()

        print("\n==============================")
        print("ТАБЛИЦА ТОКЕНОВ")
        print("==============================")

        for token in lexer.tokens:
            print(f"{token.type:<20} {token.value}")

        # ==========================================
        # ЛЕКСИЧЕСКИЕ ОШИБКИ
        # ==========================================

        if lexer.errors:

            print("\n==============================")
            print("ЛЕКСИЧЕСКИЕ ОШИБКИ")
            print("==============================")

            for err in lexer.errors:
                print(err)

            print("\nПарсер остановлен из-за ошибок лексического анализа")

            exit(1)

        # ==========================================
        # СИНТАКСИЧЕСКИЙ АНАЛИЗ
        # ==========================================

        print("\n==============================")
        print("СИНТАКСИЧЕСКИЙ АНАЛИЗ")
        print("==============================")

        ast = run_parser(lexer.tokens)

        print("\nAST:\n")

        print(format_ast(ast))

        print("\nСинтаксический анализ завершён успешно")

        # ==========================================
        # СОХРАНЕНИЕ AST
        # ==========================================

        with open("ast.json", "w", encoding="utf-8") as f:

            json.dump(
                ast.to_dict(),
                f,
                ensure_ascii=False,
                indent=2
            )

        print("\nAST сохранён в файл ast.json")

    except ParserError as err:

        print(err)

    except FileNotFoundError:

        print("Файл lab2.cpp не найден")

    except Exception as e:

        print("\nНеизвестная ошибка:")
        print(e)
