import json

from preprocessor import preprocess_cpp
from lexer import Lexer
from parser import run_parser, format_ast
from semantic import run_semantic


INPUT_FILE = "test.cpp"


def main():

    print("=" * 60)
    print("КОМПИЛЯТОР")
    print("=" * 60)

    # ==================================================
    # ЭТАП 1. ПРЕПРОЦЕССОР
    # ==================================================

    print("\n[1] ПРЕПРОЦЕССИНГ")

    with open(INPUT_FILE, "r", encoding="utf-8-sig") as f:
        source = f.read()

    cleaned, info, errors = preprocess_cpp(source)

    for msg in info:
        print("[INFO]", msg)

    if errors:
        print("\nОшибки препроцессора:")

        for err in errors:
            print(err)

        return

    with open("cleaned.cpp", "w", encoding="utf-8") as f:
        f.write(cleaned)

    print("Файл cleaned.cpp создан")

    # ==================================================
    # ЭТАП 2. ЛЕКСЕР
    # ==================================================

    print("\n[2] ЛЕКСИЧЕСКИЙ АНАЛИЗ")

    lexer = Lexer(cleaned)

    lexer.tokenize()

    if lexer.errors:

        print("\nЛексические ошибки:")

        for err in lexer.errors:
            print(err)

        return

    print(f"Токенов найдено: {len(lexer.tokens)}")

    # ==================================================
    # ЭТАП 3. ПАРСЕР
    # ==================================================

    print("\n[3] СИНТАКСИЧЕСКИЙ АНАЛИЗ")

    try:

        ast = run_parser(lexer.tokens)

    except Exception as e:

        print("Ошибка парсинга:")
        print(e)

        return

    print("AST построено успешно")

    print("\nAST:\n")
    print(format_ast(ast))

    ast_dict = ast.to_dict()

    with open("ast.json", "w", encoding="utf-8-sig") as f:

        json.dump(
            ast_dict,
            f,
            ensure_ascii=False,
            indent=2
        )

    print("\nast.json сохранён")

    # ==================================================
    # ЭТАП 4. СЕМАНТИКА
    # ==================================================

    print("\n[4] СЕМАНТИЧЕСКИЙ АНАЛИЗ")

    analyzer = run_semantic(ast_dict)

    analyzer.print_symbols()
    analyzer.print_triads()
    analyzer.print_errors()

    print("\nКомпиляция завершена")


if __name__ == "__main__":
    main()