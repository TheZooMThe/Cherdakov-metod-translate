import re
import sys
from pathlib import Path

# --- ЛИТЕРАЛЫ (строки и символы) ---
RE_LITERALS = re.compile(
    r'"(?:\\.|[^"\\])*"'      # "..."
    r"|'(?:\\.|[^'\\])*'"     # '...'
)

# --- КОММЕНТАРИИ ---
RE_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
RE_LINE_COMMENT  = re.compile(r"//.*?$", re.M)

# --- ПРОБЕЛЫ ---
RE_LEAD_WS  = re.compile(r"^[ \t]+", re.M)
RE_TRAIL_WS = re.compile(r"[ \t]+$", re.M)
RE_MULTI_WS = re.compile(r"[ \t]{2,}")

# --- ПЛОХИЕ СИМВОЛЫ ---
RE_BAD_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


# --------------------------------------------------
# ВСПОМОГАТЕЛЬНОЕ
# --------------------------------------------------

def line_of_pos(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


# --------------------------------------------------
# ЗАЩИТА СТРОК
# --------------------------------------------------

def protect_literals(text: str):
    mapping = {}
    idx = 0

    def repl(m: re.Match) -> str:
        nonlocal idx
        key = f"__LIT_{idx}__"
        mapping[key] = m.group(0)
        idx += 1
        return key

    return RE_LITERALS.sub(repl, text), mapping


def restore_literals(text: str, mapping: dict) -> str:
    for k, v in mapping.items():
        text = text.replace(k, v)
    return text


# --------------------------------------------------
# ПРОВЕРКИ
# --------------------------------------------------

def check_bad_control_chars(text: str):
    errors = []
    for m in RE_BAD_CTRL.finditer(text):
        errors.append(
            f"Недопустимый управляющий символ на строке {line_of_pos(text, m.start())}"
        )
    return errors


def check_block_comment_balance(text: str):
    errors = []
    tokens = [(m.start(), m.group(0)) for m in re.finditer(r"/\*|\*/", text)]

    stack = []
    for pos, tok in tokens:
        if tok == "/*":
            stack.append(pos)
        else:
            if not stack:
                errors.append(
                    f"Лишнее закрытие '*/' на строке {line_of_pos(text, pos)}"
                )
            else:
                stack.pop()

    if stack:
        pos = stack[-1]
        errors.append(
            f"Незакрытый комментарий '/*' (строка {line_of_pos(text, pos)})"
        )

    return errors


# --------------------------------------------------
# ОСНОВНАЯ ЛОГИКА
# --------------------------------------------------

def remove_comments(text: str):
    text = RE_BLOCK_COMMENT.sub("", text)
    text = RE_LINE_COMMENT.sub("", text)
    return text

def remove_noise(text: str):
    parts = re.split(r'(__LIT_\d+__)', text)

    result = []

    for part in parts:
        if part.startswith("__LIT_"):
            result.append(part)
            continue

        # удаляем мусорные последовательности
        part = re.sub(r'[@$^`~]{2,}', '', part)   # @@@ $$$
        part = re.sub(r'!{3,}', '', part)         # !!! (оставим одиночный !)
        part = re.sub(r'%{3,}', '', part)         # %%% (оставим % оператор)

        # удаляем смешанный мусор типа %@@@!
        part = re.sub(r'[%@!$^`~]{2,}', '', part)

        result.append(part)

    return ''.join(result)


def normalize_spaces(text: str):
    # табы → пробелы
    text = text.replace("\t", " ")

    # убрать пробелы в начале строк
    text = RE_LEAD_WS.sub("", text)

    # убрать пробелы в конце строк
    text = RE_TRAIL_WS.sub("", text)

    # несколько пробелов → один
    text = RE_MULTI_WS.sub(" ", text)

    return text


def remove_empty_lines(text: str):
    lines = text.split("\n")
    lines = [ln for ln in lines if ln.strip() != ""]
    return "\n".join(lines)


def preprocess_cpp(text: str):
    info = []
    errors = []

    # нормализация переводов строк
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # проверка символов
    errors += check_bad_control_chars(text)

    # защита строк
    protected, mapping = protect_literals(text)

    # проверка комментариев
    errors += check_block_comment_balance(protected)
    if errors:
        return "", info, errors

    # удаление комментариев
    before = len(protected)
    protected = remove_comments(protected)
    
    info.append(f"Удалено символов комментариев: ~{before - len(protected)}")



    protected = remove_noise(protected)
    # нормализация пробелов
    protected = normalize_spaces(protected)

    # удаление пустых строк
    before_lines = len(protected.split("\n"))
    protected = remove_empty_lines(protected)
    after_lines = len(protected.split("\n"))
    info.append(f"Удалено пустых строк: {before_lines - after_lines}")

    # вернуть строки
    cleaned = restore_literals(protected, mapping)

    return cleaned + "\n", info, errors


# --------------------------------------------------
# CLI
# --------------------------------------------------

def main(argv):
    if len(argv) < 2:
        print("Использование: python preprocessor.py input.cpp [-o output.cpp]")
        return 1

    input_file = Path(argv[1])
    output_file = None

    if "-o" in argv:
        i = argv.index("-o")
        if i + 1 < len(argv):
            output_file = Path(argv[i + 1])

    if not input_file.exists():
        print("Ошибка: файл не найден")
        return 1

    try:
        text = input_file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print("Ошибка чтения UTF-8")
        return 1

    cleaned, info, errors = preprocess_cpp(text)

    for msg in info:
        print("[INFO]", msg)

    if errors:
        for err in errors:
            print("[ERROR]", err, file=sys.stderr)
        return 1

    if not output_file:
        output_file = input_file.with_name("cleaned_" + input_file.name)

    output_file.write_text(cleaned, encoding="utf-8")
    print(f"[INFO] Сохранено в {output_file}")

    print("Ошибок нет")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))