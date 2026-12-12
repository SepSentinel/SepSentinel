"""Minimal S-expression reader for KiCad files."""


class Sym(str):
    """Bare (unquoted) token."""
    pass


def parse(text):
    i = 0
    n = len(text)
    stack = [[]]
    while i < n:
        c = text[i]
        if c in ' \t\r\n':
            i += 1
        elif c == '(':
            new = []
            stack[-1].append(new)
            stack.append(new)
            i += 1
        elif c == ')':
            stack.pop()
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == '\\':
                    j += 1
                    ch = text[j]
                    buf.append({'n': '\n', 't': '\t'}.get(ch, ch))
                else:
                    buf.append(text[j])
                j += 1
            stack[-1].append(''.join(buf))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()':
                j += 1
            stack[-1].append(Sym(text[i:j]))
            i = j
    assert len(stack) == 1, "unbalanced"
    return stack[0][0]


def find_all(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def find(node, name):
    for c in node:
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None
