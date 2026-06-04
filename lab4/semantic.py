import json


class Symbol:
    def __init__(self, name, sym_type):
        self.name = name
        self.type = sym_type
        self.declared = True
        self.initialized = False

    def __str__(self):
        return f"{self.name:10} | {self.type:10} | {self.declared!s:10} | {self.initialized!s:10}"


class SemanticAnalyzer:
    def __init__(self):
        self.symbols = {}
        self.errors = []
        self.triads = []

    def get_expr_type(self, node):

        if node is None:
            return None

        kind = node.get("kind")

        if kind == "LiteralExpr":

            if node["literal_type"] == "CONSTANT_INT":
                return "int"

            if node["literal_type"] == "STRING":
                return "string"

            if node["literal_type"] == "CHAR":
                return "char"

        elif kind == "IdentifierExpr":

            name = node["name"]

            if name == "std::cout":
                return "ostream"

            symbol = self.use_variable(name)

            if symbol:
                return symbol.type

        elif kind == "BinaryExpr":

            left_type = self.get_expr_type(node["left"])
            right_type = self.get_expr_type(node["right"])

            if left_type != right_type:
                self.errors.append(
                    f"Ошибка типов в выражении: {left_type} и {right_type}"
                )

            return left_type

        elif kind == "AssignExpr":

            return self.get_expr_type(node["left"])

        return "unknown"

    # -------------------------
    # Работа с таблицей символов
    # -------------------------
    def declare_variable(self, name, var_type, initialized=False):
        if name in self.symbols:
            self.errors.append(
                f"Ошибка: повторное объявление переменной '{name}'"
            )
            return

        symbol = Symbol(name, var_type)
        symbol.initialized = initialized
        self.symbols[name] = symbol

    def use_variable(self, name):
        if name not in self.symbols:
            self.errors.append(
                f"Ошибка: использование необъявленной переменной '{name}'"
            )
            return None

        return self.symbols[name]

    # -------------------------
    # Генерация триад
    # -------------------------
    def add_triad(self, op, arg1, arg2):
        self.triads.append((op, arg1, arg2))
        return len(self.triads)

    # -------------------------
    # Анализ AST
    # -------------------------
    def analyze(self, node):

        if node is None:
            return None

        kind = node.get("kind")

        if kind == "Program":
            for func in node.get("functions", []):
                self.analyze(func)

        elif kind == "FunctionDecl":
            self.current_return_type = node["return_type"]["name"]
            self.analyze(node["body"])

        elif kind == "BlockStmt":
            for stmt in node.get("statements", []):
                self.analyze(stmt)

        elif kind == "VarDeclStmt":
            for decl in node.get("declarations", []):
                name = decl["name"]
                var_type = decl["type"]["name"]

                initialized = decl.get("init") is not None

                self.declare_variable(name, var_type, initialized)

                if initialized:

                    init_type = self.get_expr_type(decl["init"])

                    if var_type != init_type:
                        self.errors.append(
                            f"Ошибка типов: нельзя инициализировать "
                            f"переменную '{name}' типа {var_type} "
                            f"значением типа {init_type}"
                        )

                    value = self.analyze(decl["init"])

                    self.add_triad(":=", name, value)

        elif kind == "LiteralExpr":
            literal_type = node["literal_type"]

            if literal_type == "CONSTANT_INT":
                return int(node["value"])

            elif literal_type == "STRING":
                return node["value"]

        elif kind == "IdentifierExpr":
            name = node["name"]

            # std::cout считаем встроенным объектом
            if name == "std::cout":
                return name

            symbol = self.use_variable(name)

            if symbol:
                return name

        elif kind == "AssignExpr":
            operator = node["operator"]

            left = node["left"]["name"]
            right = self.analyze(node["right"])

            symbol = self.use_variable(left)

            if symbol:

                # Проверка типов
                if isinstance(right, str) and right.startswith('"'):
                    right_type = "string"
                else:
                    right_type = "int"

                if symbol.type != right_type and not (
                    symbol.type == "int" and right_type == "int"
                ):
                    self.errors.append(
                        f"Ошибка типов: нельзя присвоить {right_type} "
                        f"переменной '{left}' типа {symbol.type}"
                    )

                symbol.initialized = True

            self.add_triad(operator, left, right)

        elif kind == "BinaryExpr":
            op = node["operator"]

            left = self.analyze(node["left"])
            right = self.analyze(node["right"])

            num = self.add_triad(op, left, right)

            return f"^{num}"

        elif kind == "UnaryExpr":
            op = node["operator"]

            operand = self.analyze(node["operand"])

            self.add_triad(op, operand, "-")

        elif kind == "ExprStmt":
            self.analyze(node["expr"])

        elif kind == "WhileStmt":
            self.analyze(node["condition"])
            self.analyze(node["body"])

        elif kind == "ReturnStmt":
            value = self.analyze(node["expr"])

            self.add_triad("return", value, "-")

    # -------------------------
    # Вывод результатов
    # -------------------------
    def print_symbols(self):
        print("\nТаблица символов:\n")
        print("Имя       | Тип       | Declared  | Initialized")
        print("-" * 50)

        for symbol in self.symbols.values():
            print(symbol)

    def print_triads(self):
        print("\nТриады:\n")

        for i, triad in enumerate(self.triads, start=1):
            print(f"{i}) ({triad[0]}, {triad[1]}, {triad[2]})")

    def print_errors(self):

        if self.errors:
            print("\nСемантические ошибки:\n")

            for err in self.errors:
                print(err)
        else:
            print("\nСемантический анализ завершён успешно.")


# -------------------------
# Загрузка AST
# -------------------------

def run_semantic(ast_dict):
    analyzer = SemanticAnalyzer()

    analyzer.analyze(ast_dict)

    return analyzer


if __name__ == "__main__":

    with open("ast.json", "r", encoding="utf-8") as f:
        ast = json.load(f)

    analyzer = run_semantic(ast)

    analyzer.print_symbols()
    analyzer.print_triads()
    analyzer.print_errors()