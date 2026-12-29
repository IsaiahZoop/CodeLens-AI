# Browser workspace

On this PC, double-click **Open-CodeLens.cmd**. Keep the preview terminal open. If it is already running, visit http://127.0.0.1:4173/.

For a clean checkout use Node 22, npm ci, npm run build, then npm start. Rebuild after changes. Serve only dist/ over HTTP with WebAssembly support. The [public workspace](https://isaiahzoop.github.io/CodeLens-AI/) runs on GitHub Pages. Pushes to main trigger the Pages workflow. It builds from the lockfile, runs node check-site.mjs and uploads only dist/. To roll back, revert the offending change and push the revert.

React and TypeScript manage independent drafts. CodeMirror handles Python editing. Compare highlights the block between common starting and ending lines. This can include unchanged lines between separate edits. The table lists 26 structural measurements. The model uses 47 additional features. The displayed changes describe inputs and do not explain individual tree decisions.

runtime.mjs copies the existing Python modules, boosting export and Pyodide runtime into the static build. The worker passes source as data and returns JSON. No function is executed or sent to a prediction service. Each editor accepts 32,000 UTF-16 units. Refreshing clears drafts.

## Smoke checks

- The initial order total has complexity 5, 10 statements and 89 nodes.
- Compare starts with nested search. B is favored by about 0.440. Swapping changes the sign. Identical code should tie.
- Check syntax errors, examples, metric details and report. Run .venv/Scripts/python.exe -m unittest for the Python suite. Review the third-party notices when updating dependencies.

## Metrics dialog regression checks

Repeat after changing dialog styles or editor shortcuts. Test a short desktop window and a 360 × 640 phone viewport.

| Action | Expected behavior |
| --- | --- |
| Analyze → View all 26 metrics | Scroll with the wheel or press End. The final Membership (not in) row is visible and headers stay pinned. |
| Escape | Focus returns to the button that opened the dialog. Reopening starts at the top. |
| Edit the function to contain invalid syntax and press Ctrl+Enter | The old score disappears. The error includes a line number and the shortcut leaves the code intact. |
| Compare → Load example → Order total → Compare all 26 metrics | The sample has 89 and 104 AST nodes. The last row remains reachable. Changed only displays eight measurements. |
| Swap the order-total revisions | The node delta goes from +15 to −15 and the preference reverses. |
| Compare functions with different names | Show a validation error. |
| Compare identical functions | Show no preference, zero margin and a clear empty state under Changed only. |

The scrolling bug came from clipping long content inside the fixed-height dialog. The measurement region now scrolls independently of the title and controls. Signed differences use B minus A. A higher count is neither inherently good nor bad.
