<div align="center">
  <img src="Docs/Images/JointDSL.png" width="300" height="300" alt="Joint DSL Logo">
</div>

<div align="center">
  <h1>Joint DSL</h1>
  <h3>Write Joint graphs as text, and keep the assets in sync with the files.</h3>
</div>

<p align="center">
  <a href="https://github.com/GGgRain/Unreal-Joint">
    <img src="https://img.shields.io/badge/Powered%20by-Joint-00B2EE.svg" alt="Powered by Joint">
  </a>
  <a href="https://github.com/GGgRain/JointDslVSCode">
    <img src="https://img.shields.io/badge/Editor-VS%20Code-007ACC.svg" alt="VS Code extension">
  </a>
  <a href="https://github.com/GGgRain/Unreal-Joint-DSL/stargazers">
    <img src="https://img.shields.io/github/stars/GGgRain/Unreal-Joint-DSL?" alt="Badge showing the total of project stars">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/GGgRain/Unreal-Joint-DSL?color=f85149" alt="Badge showing project license type">
  </a>
  <a href="https://discord.gg/DzNFax2aBS">
    <img src="https://img.shields.io/discord/977755047557496882?logo=discord&logoColor=white" alt="Chat on Discord">
  </a>
</p>

<p align="center">
  <a href="#about">About</a> &#xa0; | &#xa0;
  <a href="#requirements">Requirements</a> &#xa0; | &#xa0;
  <a href="#editor-support">Editor support</a> &#xa0; | &#xa0;
  <a href="#use">Use</a> &#xa0; | &#xa0;
  <a href="#example">Example</a> &#xa0; | &#xa0;
  <a href="#contents">Contents</a> &#xa0; | &#xa0;
  <a href="#license">License</a>
</p>

---

## About

A scripting language (`.jdsl`) for [Joint](https://github.com/GGgRain/Unreal-Joint), as a plugin of its own. It plugs into Joint as a file format (`UJointDslFormat`): a Joint manager links to its `.jdsl` file, and Joint does the rest (applying, the sync in the editor, the `JointScript` commandlet, `joint_scripting` in Python).

```text
JM_Greeting.jdsl  --(UJointDslFormat: compile)-->  joint-text document  --(Joint: apply)-->  JM_Greeting asset
```

### One to one with Joint

Joint DSL is Joint's own structure written as a language: nodes, the trees of fragments under them, pins and links, references
to other nodes, sub graphs and the manager. It is designed so that every use of Joint and every shape of graph can be written in
it, one to one:

- **Layer 1, Joint's grammar**, writes any Joint graph with nothing left out. A graph exported to layer 1 applies back with no
  change (checked on 32 showcase graphs).
- **Layer 2, abbreviations**, make it short. A vocabulary file defines `object`s (a name that expands to a tree of fragments)
  and `syntax` (the shape of a line or a value that becomes a call of an object). Whatever is written, the result is always a
  layer 1 tree, so the two mix freely, and what an abbreviation doesn't cover is written in layer 1.
- **The core knows no plugin.** The only class it knows is Joint's own (`JN_Foundation`). Dialogue is not built in: all of it
  comes from the Joint Native vocabulary (`joint-native.jdsl`), written with the same `object` and `syntax` as any other.

### An extension point for Joint-based plugins

Because of that, Joint DSL is where any plugin or project built on Joint gets a DSL of its own. Write a vocabulary with the
objects and line shapes your nodes need, and import it; no change to the compiler, and the editor support (checks, completion,
hover, the graph view) works on it as it is.

```text
# my-quests.jdsl: a vocabulary of a quest plugin built on Joint
# example: goal "Collect herbs" x 5
object Objective(text: text, count: number = 1):
  QF_Objective(Description=$text, RequiredCount=$count)

syntax block Goal: "goal" text:text ["x" count:number]
  = Objective(text, count)
```

```text
joint /Game/Quests/JM_Herbs
import "my-quests.jdsl"

herbs = JN_Foundation()
  goal "Collect herbs" x 5
  goal "Return to the village"
```

Vocabularies are found next to the document, in the project's `JointScripts/_dsl/`, then in this plugin's. The design of
`object`, `syntax` and vocabularies is in [Docs/JointDslGrammar.md](Docs/JointDslGrammar.md) (sections 2.2 to 2.4).

## Requirements

- Joint 2.14 or later: file links and file formats (`UJointFileFormat`, `UJointScriptingLibrary::Link`). Until 2.14 is released, use the `dev` branch of [Unreal-Joint](https://github.com/GGgRain/Unreal-Joint)
- Unreal Engine 5.0 or later
- The Python Editor Script Plugin of the engine (enabled automatically)
- [Joint Native](https://github.com/GGgRain/Unreal-Joint-Native), only for the vocabulary `joint-native.jdsl`

Its code is editor only. Its content is the example below, which a game cooks only when something references it.

## Editor support

<p align="center">
  <img src="Docs/Images/VSCode.png" alt="A Joint DSL script and its graph view in VS Code">
</p>

[Joint DSL for VS Code](https://github.com/GGgRain/JointDslVSCode) (the `.vsix` is on its [Releases](https://github.com/GGgRain/JointDslVSCode/releases) page): problems while typing, go to definition, hints, completion, a graph view beside the text, and the engine commands (apply, link). It runs this plugin's compiler, so it always matches the version of the project.

## Use

1. Put the plugin in `<Project>/Plugins/JointDSL`.
2. In the editor, right click a folder of the Content Browser and choose **New Joint DSL File...**: it writes the file from a template, creates the asset, links and saves it, and you can skip step 3. Without the editor, write `<Project>/JointScripts/Game/JM_Greeting.jdsl` (`python Tools/joint_dsl.py new /Game/JM_Greeting --template dialogue` writes a first version).
3. Apply it (creating the asset) and link the asset to it once, with the editor closed:

   ```powershell
   Plugins\Joint\Tools\JointScript.ps1 -Op apply -Path JointScripts/Game/JM_Greeting.jdsl -Create
   Plugins\Joint\Tools\JointScript.ps1 -Op link -Asset /Game/JM_Greeting -Path JointScripts/Game/JM_Greeting.jdsl
   ```

   or in the editor's Python: `js.apply("<path>.jdsl", create=True)`, then `js.link("/Game/JM_Greeting", "<path>.jdsl")` (`import joint_scripting as js`).

After that, the open editor applies the file every time it, or a vocabulary it imports, changes.

- A `.jdsl` link is read only: the format can't update a `.jdsl` file (`CreateOnly`). Edits made to the asset in the editor are reported, and exported to `Saved/JointText/Exports/` so they can be ported to the file.
- `JointScript.ps1` works on `.jdsl` files like on any other document: `validate`, `status`, `apply`, `link` with `-Path <files or folders>`, `-Linked` or `-All`. Folders skip the vocabularies (`_dsl/`).
- Exporting a Joint manager to a new `.jdsl` file (`JointScript.ps1 -Op export -Asset <asset> -Path <new file>.jdsl`) writes it in Joint's own grammar (layer 1, `joint_dsl.py decompile`), to move it to the DSL.
- No compiled document is written. `python Tools/joint_dsl.py compile <file>` prints it for debugging.
- `python Tools/joint_dsl.py convert <document>.joint.json --import <vocabulary>.jdsl ... --out <file>.jdsl` writes a document with the calls and line shapes of the vocabularies it imports, and checks that the result compiles to the same graph (parts that don't match stay in layer 1). `--keys` keeps the translation keys.
- To move an asset to a `.jdsl` file and keep its nodes (their objects and guids, so level sequences and node pointers that point at them keep working), use `Tools/AdoptAsset.ps1 -Asset <asset> -Out <file>.jdsl [-DryRun]` with the editor closed. It converts the asset, applies once a document with the asset's guids (the nodes are only renamed), and links the asset to the file (Docs/JointDslGrammar.md 4.2).
- `python Tools/joint_dsl.py compare <a> <b>` compares two graphs whatever their ids (a `.jdsl` file or a joint-text document each), after the normalizations of the design (connectors become links, text keys and editor values don't count).

## Example

`JointScripts/Examples/JM_DslExample.jdsl` is a short dialogue with a choice. It needs Joint Native. Its asset is not shipped for now; make it from the file with `JointScript.ps1 -Op apply -Create -Path Plugins/JointDSL/JointScripts/Examples/JM_DslExample.jdsl`, then link it (`-Op link -Asset /JointDSL/Examples/JM_DslExample -Path <the file>`). With the editor open, saving a change of the file then updates the asset; `JointScript.ps1 -Op status -Asset /JointDSL/Examples/JM_DslExample` says whether they agree.

## Contents

| | |
|---|---|
| `Source/JointDSL` | The editor module: the file format `UJointDslFormat`, `UJointDslLibrary` (`CompileFile`, `CreateFile`) |
| `Tools/joint_dsl.py`, `Tools/jdsl/` | The compiler (entry points, and the package: lexer, values, compiler, forms, decompile). Runs without the engine too |
| `Tools/AdoptAsset.ps1` | Moves an asset to a `.jdsl` file and keeps its nodes (export, `convert --adopt`, a dry run gate, apply, link) |
| `Tools/joint_text.py` | Validates joint-text documents against the catalog, for the compiler |
| `JointScripts/_dsl` | The JointNative vocabulary, and the templates of new files |
| `JointScripts/Examples`, `Content/Examples` | The example: its file and its asset |
| `Docs/JointDslAgentGuide.md` | For coding agents and scripts: what the language is (Joint's model, one to one), the workflow, use cases, common mistakes |
| `Docs/JointDslGrammar.md` | The design of the language (Korean, third edition): Joint's grammar, abbreviations (`object`, `syntax`), and the existing graphs in them. The only design document; section 6 says how far the compiler implements it. |

Tests: `python -m unittest discover Tools/tests`, and the automation tests `JointDSL` in the editor. Set `JOINT_PROJECT` to a project whose catalog has JointNative to also test the vocabulary and the example, and `JOINT_PLUGIN` to Joint's folder to compare `joint_text.py` with Joint's.

Files of the earlier editions of the language (`node`, `template`, `say`, `id | …` lines) don't compile: write them again in the third edition, or export the asset to a new `.jdsl` file.

## License

MIT, see `LICENSE`.
