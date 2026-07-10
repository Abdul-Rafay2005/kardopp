# Kardo++ Language Support (VS Code Extension)

Adds `.kpp` file support to VS Code:

* **Syntax highlighting** for all Kardo++ keywords, strings, numbers,
  comments, and operators.
* **A ▶ Run button** in the editor title bar (and `Ctrl+F5` /
  `Cmd+F5`) that runs the current file, exactly like the Python/C++
  extensions do.

## Requirement

The Run button shells out to a `kardopp` command, so you need the
Kardo++ interpreter installed and on your PATH:

```bash
pip install kardopp-lang
```

(or, from the interpreter's source folder: `pip install .`)

Verify it worked:

```bash
kardopp --help    # or: kardopp somefile.kpp
```

## Installing this extension

**Option A — manual (fastest, no build tools needed):**

1. Copy this whole folder into your VS Code extensions directory:
   - macOS/Linux: `~/.vscode/extensions/`
   - Windows: `%USERPROFILE%\.vscode\extensions\`
2. Reload VS Code (`Cmd/Ctrl+Shift+P` → "Developer: Reload Window").

**Option B — package as a real .vsix and install it:**

```bash
npm install -g @vscode/vsce
vsce package
code --install-extension kardopp-language-0.0.2.vsix
```

**Option C — publish to the Marketplace** so anyone can find and
install it by searching "Kardo++" in VS Code's Extensions panel, the
same way they'd install the Python extension. See the main project's
README for the full publishing walkthrough.

## Usage

Open any `.kpp` file, click the ▶ button in the top-right of the
editor (or press `Ctrl+F5`/`Cmd+F5`), and the file runs in an
integrated terminal via `kardopp <file>`.
