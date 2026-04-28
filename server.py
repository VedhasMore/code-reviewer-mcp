from fastmcp import FastMCP
import ast, re, os

mcp = FastMCP("Code Reviewer")


def _detect_lang(path: str, code: str) -> str:
    if path:
        ext = os.path.splitext(path)[1].lower()
        if ext in {'.py': 'python', '.c': 'c', '.cpp': 'cpp', '.java': 'java', '.js': 'javascript', '.ts': 'typescript', '.go': 'go', '.rs': 'rust', '.cs': 'csharp'}:
            return {'py': 'python', 'java': 'java', 'js': 'javascript', 'ts': 'typescript', 'go': 'go', 'rs': 'rust', 'cs': 'csharp'}.get(ext.strip('.'), ext.strip('.'))
    
    if re.search(r'\bpublic\s+class\b', code): return "java"
    if re.search(r'#include', code): return "cpp"
    if re.search(r'\bconsole\.log\b', code): return "javascript"
    if re.search(r'\bfunc\b.*\{', code): return "go"
    if re.search(r'\bfn\b.*->', code): return "rust"
    return "python"

def _read(code: str, path: str) -> str:
    if code.strip(): return code
    if path:
        with open(path, "r", encoding="utf-8") as f: return f.read()
    raise ValueError("Provide either `code` or `file_path`.")

def _clean(src: str, lang: str) -> str:
    """Strip comments to avoid false positive regex matches."""
    if lang == 'python':
        src = re.sub(r'#.*', '', src)
        src = re.sub(r'""".*?"""|\'\'\'.*?\'\'\'', '', src, flags=re.DOTALL)
    else:
        src = re.sub(r'//.*', '', src)
        src = re.sub(r'/\*.*?\*/', '', src, flags=re.DOTALL)
    return src

# ──────────────────────── Python AST ────────────────────────

def _py_loop_depth(node: ast.AST, depth: int=0) -> int:
    return max([depth] + [_py_loop_depth(c, depth + 1 if isinstance(c, (ast.For, ast.While)) else depth) for c in ast.iter_child_nodes(node)])

def _py_infer(n) -> str:
    if isinstance(n, ast.Constant): return type(n.value).__name__
    for t, n_str in [(ast.List, "list"), (ast.Dict, "dict"), (ast.Set, "set"), (ast.Tuple, "tuple"), (ast.Call, "call")]:
        if isinstance(n, t): return n_str
    return "expr"

# ──────────────────────── Regex / Generic ────────────────────────

def _gen_loop_depth(src: str) -> int:
    depth = max_depth = 0
    loops = []
    for line in src.splitlines():
        opens, closes = line.count('{'), line.count('}')
        if re.search(r'\b(?:for|while|loop)\b|\.forEach', line):
            loops.append(depth)
        depth += opens - closes
        max_depth = max(max_depth, len(loops))
        loops = [d for d in loops if d < depth]
    return max_depth

def _gen_is_recursive(src: str) -> bool:
    funcs = re.findall(r'\b(?:func|function|fn|def|fun|void|int|String|auto|\w+)\s+(\w+)\s*\(', src)
    return any(len(re.findall(rf'\b{f}\s*\(', src)) > 1 for f in set(funcs))

def _gen_vars(src: str, lang: str) -> list[dict]:
    # Broad regex catching `type name =` or `let name =`
    pat = r'\b(?:int|float|double|char|long|bool|String|var|let|const|val|auto)\s+(\w+)\s*(?:=|;)'
    if lang in ('go', 'rust', 'swift', 'kotlin', 'javascript', 'typescript'):
        pat = r'\b(?:var|let|const|val)\s+(\w+)\s*(?::\s*(\w+))?'
    
    found = []
    for m in re.finditer(pat, src):
        line = src[:m.start()].count('\n') + 1
        name = m.group(1)
        typ = "inferred" if len(m.groups()) < 2 or not m.group(2) else m.group(2)
        if name not in {'int','float','double','char','long','bool','String','var','let','const','val','auto','if','for','while'}:
            if not any(v['line'] == line and v['name'] == name for v in found):
                found.append({"name": name, "type": typ, "line": line})
    return found


@mcp.tool()
def check_complexity(code: str = "", file_path: str = "") -> dict:
    """Analyze time and space complexity."""
    try: src = _read(code, file_path)
    except Exception as e: return {"error": str(e)}

    lang = _detect_lang(file_path, src)
    clean = _clean(src, lang)

    if lang == "python":
        tree = ast.parse(src)
        depth = _py_loop_depth(tree)
        is_rec = any(isinstance(n, ast.Call) and getattr(n.func, 'id', '') in {f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)} for n in ast.walk(tree))
        space = any(isinstance(n, (ast.List, ast.Dict, ast.Set)) for n in ast.walk(tree))
    else:
        depth = _gen_loop_depth(clean)
        is_rec = _gen_is_recursive(clean)
        space = bool(re.search(r'\b(?:new|malloc|make|\[\]|\{\})\b', clean))

    tips = ["Complexity looks good."] if depth < 2 and not is_rec else []
    if depth >= 2: tips.append("Nested loops detected — flatten or optimize.")
    if depth >= 3: tips.append("High time complexity (≥ O(n³)).")
    if is_rec: tips.append("Recursive call detected — verify base case.")

    return {
        "language": lang,
        "time_complexity": f"O(n^{depth})" if depth > 1 else ("O(n)" if depth == 1 else "O(1)"),
        "space_complexity": "O(n)" if space else "O(1)",
        "loop_nesting_depth": depth,
        "is_recursive": is_rec,
        "suggestions": tips,
    }

@mcp.tool()
def variable_inspector(code: str = "", file_path: str = "") -> dict:
    """Inspect variables for naming and type transitions."""
    try: src = _read(code, file_path)
    except Exception as e: return {"error": str(e)}

    lang = _detect_lang(file_path, src)
    clean = _clean(src, lang)
    
    style = "snake_case / UPPER_CASE" if lang in ('python', 'c', 'rust') else "camelCase"
    ok_fn = lambda n: bool(re.match(r'^[a-z_][a-z0-9_]*$|^[A-Z][A-Z0-9_]*$', n)) if lang in ('python', 'c', 'rust') else bool(re.match(r'^[a-z][a-zA-Z0-9]*$', n))

    variables, warnings, seen = [], [], {}

    if lang == "python":
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                variables.append({"name": node.targets[0].id, "type": _py_infer(node.value), "line": node.lineno})
    else:
        variables = _gen_vars(clean, lang)

    for v in variables:
        v["convention_ok"] = ok_fn(v["name"])
        if not v["convention_ok"]:
            warnings.append(f"L{v['line']}: '{v['name']}' — use {style}.")
        if v["name"] in seen and seen[v["name"]] != v["type"]:
            warnings.append(f"L{v['line']}: '{v['name']}' changed type {seen[v['name']]} -> {v['type']}.")
        seen[v["name"]] = v["type"]

    return {
        "language": lang,
        "naming_convention": style,
        "variables": variables,
        "warnings": warnings,
        "summary": {
            "total": len(variables),
            "convention_issues": sum(1 for v in variables if not v["convention_ok"])
        }
    }

if __name__ == "__main__":
    mcp.run()
