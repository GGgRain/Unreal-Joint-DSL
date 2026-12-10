# Joint DSL agent guide

This guide is for coding agents and scripts that write or change Joint graphs in Joint DSL (`.jdsl` files). It assumes no open editor UI.

- Read first: [the idea of Joint](https://github.com/GGgRain/Unreal-Joint/blob/main/Docs/JointAgentGuide.md#0-the-idea-logic-hung-on-a-tree) (in a project, `Plugins/Joint/Docs/JointAgentGuide.md`, section 0). Everything below assumes it: foundations hold the place, fragments hold the logic, and a node plays its fragment tree in pre-order.
- The language: [JointDslGrammar.md](JointDslGrammar.md), the design (in Korean). This guide cites its sections ("grammar 1.5") and doesn't repeat them.
- The vocabularies: `JointScripts/_dsl/*.jdsl`. Each object and line shape has a comment and an `# example:` line.

Paths below are from the project: the compiler is `Plugins/JointDSL/Tools/joint_dsl.py`, Joint's tools are in `Plugins/Joint/Tools/`.

## 1. What Joint DSL is

**A text for Joint's model, one to one.** Joint DSL writes the objects and the trees of a Joint graph and nothing else. A line is a node or a fragment, the indentation is the attachment, `->` is a link, `@id` is a node reference. It compiles to a joint-text document, which Joint applies like any other. Nothing in the language is about dialogue.

It has two layers (grammar 0):

| Layer | What it is | Who defines it |
|---|---|---|
| 1. Joint's grammar | Every node, fragment, pin, link, sub graph and editor-only item written as it is: `id = Class(Prop=value)`, a block under it for its fragments. Any Joint graph can be written in it. | The core |
| 2. Abbreviations | `object`: a name that stands for a subtree. `syntax`: a line shape that stands for an object call. A few core rules (unnamed lines, short class names, paragraphs, notes, named links). | Vocabularies (`joint-native.jdsl`, the project's), and the core rules |

Whatever you write in layer 2 expands to layer 1, and the two mix freely. With the JointNative vocabulary, this one line:

```text
greet = host -> guest: "Welcome!"
```

is this tree (`joint_dsl.py compile` prints the document, `decompile` writes it back as layer 1):

```text
greet = JN_Foundation()
  greet.seq = DF_Sequence()
    greet.who = DF_SpeakerAndListener(Speakers=[@host], Listeners=[@guest])
    greet.text = DF_Text(Text="Welcome!", TextStyleInstance=@style)
    greet.wait = DF_ServerClient_WaitSkip()
```

What this means for you:

- **The compiled document is the truth.** When you are not sure what a line makes, compile it and read the tree.
- **Layer 1 always works.** When no abbreviation fits, write that part in layer 1, inside or next to abbreviated lines (grammar 3.2).
- **Vocabularies are where reuse goes.** When a pattern of fragments repeats, define an `object` (and, if it reads better, a `syntax`) in the project's vocabulary instead of copying the fragments.
- **The core knows only Joint.** Dialogue (`Said`, `Choice`, `Wait`, `Branch`, ...) comes from `joint-native.jdsl`; a project adds its own vocabulary (ex, a game's `barks.jdsl` for short barks).

## 2. Files

| Path | What |
|---|---|
| `JointScripts/<folders>/JM_X.jdsl` | A graph. Its first line is `joint /Game/<folders>/JM_X`, the asset it makes. |
| `JointScripts/_dsl/*.jdsl` | Vocabularies: `const`, `object`, `syntax`, `import`. A document imports them: `import "joint-native.jdsl"`. Found next to the document, then in the project's `JointScripts/_dsl/`, then in the plugin's. |
| `JointScripts/_dsl/_new/*.jdsl` | Templates of new files (`joint_dsl.py new --list`). |
| `JointScripts/_schema/joint-catalog.json` | The classes, properties, pins and tags of the project, written by Joint (`JointScript.ps1 -Op catalog`). Generated; never edit it. |

The asset is linked to its `.jdsl` file, read only: **edit the file, never the asset.** With the editor open, saving the file (or a vocabulary it imports) applies it. The asset keeps nothing the file doesn't say, except positions and editor values the file leaves out.

## 3. Workflow

1. **Find the source.** `Plugins/Joint/Tools/JointScript.ps1 -Op status -Asset <package>` says which file the asset is linked to. Edit that file.
2. **Find the words.** Read the vocabularies the file imports. For a class, `python Plugins/Joint/Tools/joint_text.py describe <Class>` shows what it does while it plays, its properties and its pins. If the catalog is older than the C++ classes or tags, write it again: `JointScript.ps1 -Op catalog`.
3. **Write.** Start a new file from a template (`joint_dsl.py new /Game/X/JM_Y --template dialogue --out <file>`) or from a similar file.
4. **Check without the engine.** `python Plugins/JointDSL/Tools/joint_dsl.py check <file>`. Fix every error. An `info` that a pin "is not a default output pin" is fine when the node makes that pin from its properties (ex, the numbered pins of a random pick).
5. **Check with the engine.** `JointScript.ps1 -Op validate -Path <file>`: the attach rules and the compile checks the node classes have in code.
6. **Apply.** Save the file with the editor open, or with the editor closed: `JointScript.ps1 -Op apply -Path <file>` (`-Create` for a new asset, then `-Op link -Asset <package> -Path <file>` once).
7. **Confirm.** `JointScript.ps1 -Op status -Path <file>` (or `-Linked`): the asset and the file agree.
8. **Commit the file with its saved asset.** The game cooks the asset, not the file. The commandlet's `apply` saves the asset; with the editor open, a person saves it. Two people's changes to one file merge as text; an asset conflict is resolved by taking either side, applying the merged file and saving ([Joint: Source control](https://github.com/GGgRain/Unreal-Joint/blob/main/Docs/JointTextFormat.md#source-control); in a project, `Plugins/Joint/Docs/JointTextFormat.md`).

Other commands of `joint_dsl.py`:

| Command | Use |
|---|---|
| `compile <file>` | Print the joint-text document the file makes. |
| `analyze <file>` | What editors show, as JSON: problems, definitions, references, the line of each node, `textKeys`. |
| `decompile <document>` | A joint-text document as layer 1. |
| `convert <document> --import <vocabulary>... --out <file> [--keys]` | A document as layer 2, with the vocabularies' calls and shapes where they match; checked by compiling it again. |
| `compare <a> <b>` | Whether two graphs are the same (a `.jdsl` file or a document each), whatever their ids. |
| `keys <file> [--write] [--from <export>]` | The text keys Joint gives the texts written without one; `--write` writes them into the file (section 6). |

## 4. Writing it

The rules agents need most. The grammar has the rest.

- **A line is a node or a fragment.** A top level line is a node; an indented line is a fragment of the line above it; the order of the lines is the order of the fragments (grammar 1.3). A fragment written at the top level is put in a `JN_Foundation` of the same name (grammar 2.1).
- **`id` is the identity.** The node's guid comes from the asset and the id, so renaming an id makes a new node (references from other assets and translations of its texts stop following it). Keep the ids that are there. A line without `id =` gets `<parent id>.<class>`; name the nodes you link to or point at.
- **Paragraphs are flows.** Top level lines without a blank line between them are linked in order; the first paragraph starts from `start`. A line that links by itself (a branch, a choice, a random pick) ends the chain. `-> x` on its own line links the line above to `x` (grammar 2.1).
- **Links go out of the pin's owner.** `a -> b` when `a` has one way out; `decide:True -> open` from a pin a fragment makes; `:True -> open` inside the block of the fragment that owns the pin (grammar 1.5).
- **One link per output pin.** Joint keeps one link on an output pin, so a pin going to two places is an error. Go to one node and split there.
- **Node references.** `@host` points at a node or fragment by id: participants, styles, widgets the manager holds.
- **The manager.** `manager` and the block under it: the fragments the whole graph shares (grammar 1.4). With JointNative: `widget = DialogueWidget()`, `style = TextStyle(...)`, `host = Participant(Tag)`.
- **Values.** `"text"`, numbers, `true`/`false`, `none` (leave the class default), `Enum`, `Game.Tag`, asset paths, `[lists]`, `{maps}`, `Struct{ A=1 }`, `$const` (grammar 1.7). Value shapes of the vocabulary: `2s`, `50%`.
- **Notes.** `note "..."` above some lines puts a comment box around the nodes made by the rest of the paragraph. It doesn't change how the graph plays and doesn't break the paragraph.
- **Named links.** `a -> b as "Again"` (also `:Pin -> b as "Again"`, `-> b as "Again"`) is a jump: Joint draws a pair of connectors instead of a long wire. Use it for loops and for links across the graph. All links with one name in a graph go to the same node.
- **Sub graphs.** `name = graph(in=[...], out=[...])` with its nodes in the block (grammar 1.6).
- **Editor-only.** `comment`, `connector()`, `layout(...)`, `ed {...}` exist in layer 1 (grammar 1.8). Leave positions out: Joint places new nodes and keeps the positions of the others.

## 5. Use cases

The examples compile with the JointNative vocabulary (and, for 5.4, a project vocabulary). Shorter versions of the manager are left out after the first.

### 5.1 A conversation with a choice

The plugin's example, `JointScripts/Examples/JM_DslExample.jdsl`:

```text
joint /JointDSL/Examples/JM_DslExample
import "joint-native.jdsl"

manager
  widget = DialogueWidget()
  style  = TextStyle(/JointNative/Widget/RichText/DT_JointSampleTextStyleTable.DT_JointSampleTextStyleTable)
  host   = Participant(JointDSL.Sample.Host)
  guest  = Participant(JointDSL.Sample.Guest)

greet  = host -> guest: "Welcome to the kitchen! Ready to cook?"
answer = guest -> host: "Almost. What do we make first?"
  - "Soup" -> soup
  - "Salad" -> salad

soup = host -> guest: "Then fetch the big pot."
  Wait(1)
  " And mind the stove."
-> done

salad = host -> guest: "Then wash the greens."
-> done

done = host: "Good. Let's begin."
```

- `who -> to: "text"` is one beat: a sequence of the speaker, the text and, at its end, a wait for the players to skip. The block under it goes into the sequence in order: more text, `Wait(1)`, a pose.
- The beat waits once, at its end, unless the block ends with `Wait(...)`, has `Skip()`, has choices, or the line says `wait=false` (grammar 3.1).
- `- "text" -> node` lines are the choices of a vote; the vote is the way out of the beat.

### 5.2 A condition, a loop and a note

```text
note "The host knocks until someone answers."
knock = host: "Anyone home?"
check = Branch(yes=open, no=again)
  DF_Condition_IsParticipantValid(Participant=@guest) && !DF_Condition_IsNetworking()

again = host: "I'll knock again."
  Wait(2s)
-> knock as "Knock"

open = guest -> host: "Come in!"
```

- `Branch(yes, no)` is a branching fragment; the block under it is its condition. A condition line joins condition fragments with `&&`, `||`, `!` and parentheses: here `AND(IsParticipantValid, NOT(IsNetworking))`. Any condition fragment of the project can stand in it.
- `-> knock as "Knock"` goes back to `knock` through a pair of connectors named Knock.
- The note puts a comment box around `knock` and `check`.

### 5.3 Layer 1: a graph that isn't dialogue

No vocabulary, only classes:

```text
joint /Game/Guide/JM_GuidePatrol

manager
  guard = DF_Participant(ParticipantTag=JointDSL.Sample.Host)

patrol = JN_Foundation()
  steps = DF_Sequence()
    DF_Sustain(Duration=1)
    DF_Sustain(Duration=2)
  decide = DF_Branching()
    DF_Condition_IsParticipantValid(Participant=@guard)
    :True -> rest
    :False -> patrol

rest = JN_Foundation()
```

When such a graph repeats a shape, give it words in a vocabulary (grammar 3.6):

```text
syntax block Transition: "on" event:tag "->" target:node
  = OnEvent(event) -> target
```

### 5.4 A project vocabulary: barks

Say a game plays short barks (a line a character says on an event) from small graphs, written with its own vocabulary `barks.jdsl`. The vocabulary holds what every bark has (`BarkCast()` on the manager), a bark line (`object Bark`, written `speaker: "text"` by `syntax top BarkLine`) and a random pick:

```text
joint /Game/Barks/DM_Hit
import "barks.jdsl"

const hit = /Game/Barks/Expressions/DA_Expression_Hit

manager
  BarkCast()

pick = Random(ouch, ow, ah, hurts)

ouch = speaker: "Ow!"#FE556B3442C3AF293126E6BB2AE2DA7C expression=$hit

ow = speaker: "Ouch, that stings!"#416FB36A4EDC3C549AD0E4A3B152FC8F expression=$hit
```

(two of the four lines shown). Read `joint-native.jdsl` to see how `object` bodies use `$id`, `if`, `for`, `slot` and node references (grammar 2.2).

### 5.5 New logic: a fragment, then words for it

When no fragment does what the graph needs:

1. Write the fragment class: one job, its playback rule in the class comment ([Write a C++ fragment](https://github.com/GGgRain/Unreal-Joint/blob/main/Docs/JointAgentGuide.md#7-write-a-c-fragment)). Build.
2. Write the catalog again: `JointScript.ps1 -Op catalog`. The compiler now knows the class, its properties and its pins.
3. Use it in layer 1 at once: `DF_MyThing(Prop=1)` under a node.
4. When it is used often, give it a name in the project vocabulary:

   ```text
   # What it does, in one line.
   # example: Shake(robot, strength=2)
   object Shake(who: participant, strength: number = none):
     DF_MyShake(Target=@$who, Strength=$strength)
   ```

   Parameters have types (`participant`, `node`, `text`, `number`, `tag`, `asset<Class>`, ...); `none` as a default leaves the property out (grammar 2.2). The comment and the `# example:` line are what editors and agents show for it.

### 5.6 Moving an existing asset to the DSL

The converter names the nodes from their content, so its file applied as it is would make every node again: new objects and guids, and what points at them from outside (a level sequence's Joint section, another asset's node pointer) breaks. Adopt the nodes instead (grammar 4.2), with the editor closed:

1. Check first: `Plugins/JointDSL/Tools/AdoptAsset.ps1 -Asset <package> -Out <file>.jdsl -Import joint-native.jdsl,<project>.jdsl -DryRun`. It converts the asset and makes sure that applying the file would only rename its nodes. Nothing is changed.
2. Run it without `-DryRun`. The nodes are renamed in place (their objects, guids, positions and text keys stay), the asset is linked to the file, and `status` must report them in sync.
3. Commit the file with the saved asset.

It stops, changing nothing, when the file doesn't make the same graph, or when a node that no link reaches has a twin (it can't tell which one it was made from): link that node, or write the file by hand from `joint_dsl.py convert <export> --keys --out <file>.jdsl`.

### 5.7 Mixing: an abbreviation inside layer 1

A fragment that attaches to the node itself (ex, a break that interrupts the line) needs the node written in layer 1, with the beat inside it (grammar 3.2; `Break` and `OnCollision` are words of the showcase vocabulary):

```text
hello = JN_Foundation()
  robot:
    "Hello! Welcome to the world of Joint!"
  Break(ouch)
    OnCollision($pekorobo)
```

`robot:` is a sequence attached to `hello`; `Break` is attached to `hello` next to it. No special rule: indentation is attachment.

## 6. Ids, texts and keys

- Keep `id`s. Renaming one makes a new node.
- Write texts in English (the source language); translations come from the localization pipeline.
- A text key, `"Hello"#58C150244D64BF931C8DCF9CD4096DCF`, keeps the text's translations. Keep the keys that are there; when you change a line, change only the text in the quotes. Don't make keys up.
- A text written without a key gets one from Joint: the key it already has, else one derived from the asset, the node id and the property path. `joint_dsl.py keys <file> --write` writes those keys into the file, so they stay with the text when its node is renamed. The VS Code extension does this on save. Writing them changes nothing in the asset.

## 7. Common mistakes

| Mistake | What happens | Do instead |
|---|---|---|
| Editing the asset in the editor | The file wins at the next apply; the edit is exported to `Saved/JointText/Exports/` | Edit the `.jdsl` file. |
| A fragment class at the top level, expecting it to be a node | It is put in a `JN_Foundation` named after the line (that is usually what you want) | Write `x = JN_Foundation()` with the fragment under it when the node needs more than one fragment tree. |
| Two links from one output pin | Compile error | Link to one node and branch there. |
| A choice or a branch in the middle of a paragraph, expecting the next line to follow | A line that links by itself ends the chain | Link its ways out (`- "Yes" -> yes`, `Branch(yes=...)`), and start the next part as its own paragraph. |
| Renaming ids to tidy up | New nodes: other assets' references and the texts' translations are lost | Keep ids; rename only new lines. |
| A text key copied to another line | Two texts with one key: Joint refuses a key used with a different text in the same package | Leave the new line without a key (`keys` gives it one). |
| Repeating the same fragments in many lines | Long files that drift apart | Define an `object` in the project vocabulary. |
| Writing a property the links fill (ex, a branch's `TrueNode`) | Ignored or reported | Write the link from the pin. |
| Inventing a gameplay tag or a class name | `check` (tags from the catalog) or `validate` fails | Use the catalog (`joint_text.py classes`, `describe`); add tags in the project first. |
| Committing the `.jdsl` file without its saved asset | The game plays the old graph; `status -Linked` fails, and other editors list the asset as differing when they start | Apply, save, and commit both. |
| Adding dialogue words to the core or to Joint | Every project gets them | Put them in a vocabulary. |

## 8. Before you finish

- `joint_dsl.py check` passes on every file you changed, and on the files that import a vocabulary you changed.
- `JointScript.ps1 -Op validate` passes; the assets are applied, saved, and `status` reports them in sync. Each changed file is committed with its asset.
- No `id` or text key that was there is changed or lost.
- New repeated patterns are vocabulary objects, with a comment and an `# example:` line.
