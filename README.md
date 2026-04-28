# 🔍 Code Reviewer MCP

A powerful **Model Context Protocol (MCP) server** for static code analysis. This tool helps developers identify potential issues in their code, including high time/space complexity and naming convention violations, across multiple programming languages.

---

## ✨ Features

- **Language Detection**: Automatically identifies the language (Python, Java, C++, Go, Rust, etc.) from file extensions or code snippets.
- **Complexity Analysis**: Estimates time (Big O) and space complexity based on loop nesting depth and recursion.
- **Variable Inspector**: Scans for variable naming convention issues (snake_case vs camelCase) and tracks type transitions.
- **Comment Stripping**: Intelligent pre-processing to avoid false positives from commented-out code.

---

## 🛠️ Tools

### `check_complexity`
Analyze code for time and space complexity.
- **Input**: `code` (string) or `file_path` (string).
- **Output**: Language detected, complexity estimates, nesting depth, and optimization suggestions.

### `variable_inspector`
Inspect variables for naming and type consistency.
- **Input**: `code` (string) or `file_path` (string).
- **Output**: List of variables with their types, naming convention compliance, and warnings.

---

## 🚀 Setup

### 1. Install dependencies

```bash
pip install fastmcp
```

### 2. Connect to your MCP client

**Claude Desktop**:
```json
{
  "mcpServers": {
    "code-reviewer": {
      "command": "python",
      "args": ["/absolute/path/to/Code_Reviewer_MCP/server.py"]
    }
  }
}
```

---

## 📂 Supported Languages

- **Full AST Support**: Python
- **Regex-based Support**: Java, C, C++, C#, Go, Rust, JavaScript, TypeScript, Swift, Kotlin.

---

