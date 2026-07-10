// extension.js
//
// Activates the Kardo++ VS Code extension. Adds a "Run Kardo++ File"
// command (and a ▶ run button in the editor title bar, just like the
// official Python/C++ extensions) that runs the currently open .kpp
// file using the `kardopp` command-line tool.
//
// Requires the Kardo++ interpreter to be installed and on PATH:
//     pip install kardopp-lang
// (see the kardopp-lang project's README for details).

const vscode = require("vscode");

function activate(context) {
  const runFile = vscode.commands.registerCommand("kardopp.runFile", () => {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showErrorMessage("Open a .kpp file first.");
      return;
    }

    const doc = editor.document;
    if (doc.languageId !== "kardopp") {
      vscode.window.showErrorMessage("This isn't a Kardo++ (.kpp) file.");
      return;
    }

    // Save unsaved changes before running, like most language runners do.
    doc.save().then(() => {
      const filePath = doc.fileName;
      const terminalName = "Kardo++";
      let terminal = vscode.window.terminals.find((t) => t.name === terminalName);
      if (!terminal) {
        terminal = vscode.window.createTerminal(terminalName);
      }
      terminal.show();
      terminal.sendText(`kardopp "${filePath}"`);
    });
  });

  context.subscriptions.push(runFile);
}

function deactivate() {}

module.exports = { activate, deactivate };
