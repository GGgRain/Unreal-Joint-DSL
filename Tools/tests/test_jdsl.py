"""Unit tests of the Joint DSL compiler (3rd edition). Standard library only: python -m unittest discover Tools/tests"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import joint_dsl  # noqa: E402
import joint_text as jt  # noqa: E402
from jdsl import api, writer  # noqa: E402

FOUNDATION = "/Script/Joint.JN_Foundation"


def node_class(path, kind, properties=(), pins=()):
    return {"class": path, "kind": kind, "properties": list(properties),
            "pins": [{"name": name, "direction": direction} for name, direction in pins]}


POINTER = {"type": "struct", "struct": "/Script/Joint.JointNodePointer"}

CATALOG = {
    "format": "joint-catalog",
    "version": 2,
    "nodeKinds": {"manager": {"pins": [{"name": "Start", "direction": "output"}]},
                  "connector": {"pins": [{"name": "In", "direction": "input"}, {"name": "Out", "direction": "output"}]},
                  "reroute": {"pins": [{"name": "In", "direction": "input"}, {"name": "Out", "direction": "output"}]}},
    "classes": [
        node_class(FOUNDATION, "base", pins=[("In", "input"), ("Out", "output")]),
        node_class("/Script/T.DF_Text", "fragment", [{"name": "Text", "type": "text"}, dict(POINTER, name="Style")]),
        node_class("/Script/T.DF_Sequence", "fragment"),
        node_class("/Script/T.DF_Sustain", "fragment", [{"name": "Duration", "type": "number"}]),
        node_class("/Script/T.DF_Select", "fragment", pins=[("Out", "output")]),
        node_class("/Script/T.DF_Vote", "fragment", [{"name": "Countdown", "type": "number"}]),
        node_class("/Script/T.DF_Event", "fragment", [{"name": "Tag", "type": "gameplayTag"}], pins=[("Out", "output")]),
        node_class("/Script/T.DF_And", "fragment"),
        node_class("/Script/T.DF_Or", "fragment"),
        node_class("/Script/T.DF_Not", "fragment"),
        node_class("/Script/T.DF_IsDay", "fragment"),
        node_class("/Script/T.DF_IsLate", "fragment"),
        node_class("/Script/T.DF_Branching", "fragment", pins=[("True", "output"), ("False", "output")]),
        node_class("/Script/T.DF_Participant", "fragment", [{"name": "ParticipantTag", "type": "gameplayTag"}]),
        node_class("/Script/T.DF_Speakers", "fragment", [{"name": "Speakers", "type": "array", "element": POINTER}]),
        node_class("/Script/T.DF_SpeakerAndListener", "fragment", [{"name": "Speakers", "type": "array", "element": POINTER}]),
        node_class("/Script/T.DF_Montage", "fragment", [{"name": "Montage", "type": "softObject", "class": "/Script/Engine.AnimMontage"},
                                                         {"name": "Play Rate", "type": "number"}]),
        node_class("/Script/T.DF_Joints", "fragment", [
            {"name": "Managers", "type": "map", "key": {"type": "gameplayTag"}, "value": {"type": "softObject"}},
            {"name": "Weights", "type": "map", "key": {"type": "integer"}, "value": {"type": "number"}},
            {"name": "Where", "type": "struct", "struct": "/Script/CoreUObject.Transform"},
            {"name": "Tint", "type": "struct", "struct": "/Script/CoreUObject.LinearColor"},
        ]),
    ],
    "structs": {
        "/Script/Joint.JointNodePointer": {"fields": [{"name": "Node", "type": "nodeReference"}]},
        "/Script/CoreUObject.Transform": {"fields": [{"name": "Rotation", "type": "struct", "struct": "/Script/CoreUObject.Quat"},
                                                     {"name": "Translation", "type": "struct", "struct": "/Script/CoreUObject.Vector"},
                                                     {"name": "Scale3D", "type": "struct", "struct": "/Script/CoreUObject.Vector"}]},
        "/Script/CoreUObject.Quat": {"fields": [{"name": n, "type": "number"} for n in "XYZW"]},
        "/Script/CoreUObject.LinearColor": {"fields": [{"name": n, "type": "number"} for n in "RGBA"]},
        "/Script/CoreUObject.Vector": {"fields": [{"name": "X", "type": "number"}, {"name": "Y", "type": "number"}, {"name": "Z", "type": "number"}]},
    },
    "objects": {},
    "enums": {},
}


class Case(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.scripts = os.path.join(self.directory, "JointScripts")
        os.makedirs(os.path.join(self.scripts, "_schema"))
        os.makedirs(os.path.join(self.scripts, "_dsl"))
        self.catalog = os.path.join(self.scripts, "_schema", "joint-catalog.json")
        with open(self.catalog, "w", encoding="utf-8") as file:
            json.dump(CATALOG, file)

    def tearDown(self):
        shutil.rmtree(self.directory)

    def write(self, name, text):
        path = os.path.join(self.scripts, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as file:
            file.write(textwrap.dedent(text).lstrip("\n"))
        return path

    def compile(self, text, name="JM_Test.jdsl"):
        path = self.write(name, text)
        document, messages = api.compile_file(path, self.catalog)
        return document, messages

    def ok(self, text, **kwargs):
        document, messages = self.compile(text, **kwargs)
        self.assertIsNotNone(document, messages.format())
        return json.loads(jt.to_canonical_text(document))

    def fails(self, text, part):
        document, messages = self.compile(text)
        self.assertIsNone(document)
        self.assertIn(part, messages.format())
        return messages

    @staticmethod
    def graph(document, graph_id="root"):
        return next(graph for graph in document["graphs"] if graph["id"] == graph_id)

    def nodes(self, document, graph_id="root"):
        return {node["id"]: node for node in self.graph(document, graph_id)["nodes"]}

    def links(self, document, graph_id="root"):
        return [(l["from"], l["fromPin"], l["to"], l["toPin"]) for l in self.graph(document, graph_id)["links"]]

    @staticmethod
    def tree(node):
        return [node["id"]] + [Case.tree(fragment) for fragment in node.get("fragments", [])]


class LayerOneTests(Case):
    def test_nodes_fragments_and_ids(self):
        doc = self.ok("""
            joint /Game/JM_Test
            manager
              door = DF_Participant(ParticipantTag=Game.Door)
            patrol = JN_Foundation() layout(10, 20)
              steps = DF_Sequence()
                DF_Sustain(Duration=1)
                DF_Sustain(Duration=2)
              DF_Text(Text="hi", Style=@door)
            """)
        nodes = self.nodes(doc)
        self.assertEqual(self.tree(nodes["patrol"]), ["patrol", ["steps", ["steps.df_sustain"], ["steps.df_sustain-2"]], ["patrol.df_text"]])
        self.assertEqual(nodes["patrol"]["layout"], {"x": 10, "y": 20})
        self.assertEqual(nodes["patrol"]["fragments"][1]["props"]["Style"], {"Node": {"$node": "door"}})
        self.assertEqual(nodes["manager"]["fragments"][0]["props"]["ParticipantTag"], "Game.Door")
        self.assertEqual(self.links(doc), [("manager", "Start", "patrol", "In")])

    def test_block_links(self):
        doc = self.ok("""
            joint /Game/JM_Test
            patrol = JN_Foundation()
              decide = DF_Branching()
                :True -> open
                :False -> patrol

            open = JN_Foundation()
            """)
        self.assertEqual(self.links(doc), [("manager", "Start", "patrol", "In"), ("decide", "True", "open", "In"), ("decide", "False", "patrol", "In")])

    def test_top_links_and_quoted_pins(self):
        doc = self.ok("""
            joint /Game/JM_Test
            start -> a
            a = JN_Foundation()
              brk = DF_Branching()

            b = JN_Foundation()

            brk:"On Break" -> b
            a:Out -> b:In
            """)
        self.assertEqual(self.links(doc), [("manager", "Start", "a", "In"), ("brk", "On Break", "b", "In"), ("a", "Out", "b", "In")])

    def test_paragraphs(self):
        doc = self.ok("""
            joint /Game/JM_Test
            a = JN_Foundation()
            b = JN_Foundation()
            -> d

            c = JN_Foundation()
            d = JN_Foundation()
            """)
        self.assertEqual(sorted(self.links(doc)), sorted([("manager", "Start", "a", "In"), ("a", "Out", "b", "In"),
                                                          ("b", "Out", "d", "In"), ("c", "Out", "d", "In")]))

    def test_a_line_that_links_by_itself_ends_the_flow(self):
        doc, messages = self.compile("""
            joint /Game/JM_Test
            a = JN_Foundation()
              DF_Branching()
                :True -> c
            b = JN_Foundation()
            c = JN_Foundation()
            """)
        self.assertIsNotNone(doc, messages.format())
        self.assertNotIn(("a", "Out", "b", "In"), self.links(json.loads(jt.to_canonical_text(doc))))

    def test_fragment_at_the_top_goes_into_a_node(self):
        doc = self.ok("""
            joint /Game/JM_Test
            wait = DF_Sustain(Duration=2)
            """)
        self.assertEqual(self.tree(self.nodes(doc)["wait"]), ["wait", ["wait.df_sustain"]])
        self.assertEqual(self.nodes(doc)["wait"]["class"], FOUNDATION)

    def test_paragraph_gives_way_to_a_written_link(self):
        doc = self.ok("""
            joint /Game/JM_Test
            a = JN_Foundation()
            b = JN_Foundation()
            c = JN_Foundation()

            a -> c
            """)
        links = self.links(doc)
        self.assertIn(("a", "Out", "c", "In"), links)
        self.assertNotIn(("a", "Out", "b", "In"), links)
        self.assertIn(("b", "Out", "c", "In"), links)

    def test_an_output_pin_holds_one_link(self):
        self.fails("""
            joint /Game/JM_Test
            a = JN_Foundation()

            b = JN_Foundation()

            c = JN_Foundation()

            a -> b
            a -> c
            """, "An output pin holds one link")

    def test_sub_graph(self):
        doc = self.ok("""
            joint /Game/JM_Test
            combat = graph(in=[Start], out=[Won, Lost])
              fight = JN_Foundation()
                DF_Branching()
                  :True -> out:Won
                  :False -> out:Lost

            reward = JN_Foundation()
            combat:Won -> reward
            combat:Lost -> combat
            """)
        nodes = self.nodes(doc)
        self.assertEqual(nodes["combat"], {"id": "combat", "kind": "composite", "graph": "combat", "pins": {"in": ["Start"], "out": ["Won", "Lost"]}})
        sub = self.nodes(doc, "combat")
        self.assertEqual(sub["combat.entry"], {"id": "combat.entry", "kind": "tunnel", "tunnel": "entry"})
        self.assertEqual(sorted(self.links(doc, "combat")), sorted([("combat.entry", "Start", "fight", "In"),
                                                                    ("fight.df_branching", "True", "combat.exit", "Won"),
                                                                    ("fight.df_branching", "False", "combat.exit", "Lost")]))
        self.assertIn(("combat", "Won", "reward", "In"), self.links(doc))
        self.assertIn(("combat", "Lost", "combat", "Start"), self.links(doc))

    def test_links_stay_in_their_graph(self):
        self.fails("""
            joint /Game/JM_Test
            inner = graph(in=[In], out=[Out])
              x = JN_Foundation()
            y = JN_Foundation()
            x -> y
            """, "in another graph")

    def test_map_values(self):
        doc = self.ok("""
            joint /Game/JM_Test
            j = DF_Joints(Managers={Game.A: /Game/JM_A, Game.B: /Game/JM_B}, Weights={1: 0.5, 2: 2}, Where={"Translation": {"X": 1, "Y": 0, "Z": 2}})
            """)
        props = self.nodes(doc)["j"]["fragments"][0]["props"]
        self.assertEqual(props["Managers"], {"Game.A": "/Game/JM_A.JM_A", "Game.B": "/Game/JM_B.JM_B"})
        self.assertEqual(props["Weights"], [{"key": 1, "value": 0.5}, {"key": 2, "value": 2}])
        self.assertEqual(props["Where"], {"Translation": {"X": 1, "Y": 0, "Z": 2}})

    def test_editor_only(self):
        doc = self.ok("""
            joint /Game/JM_Test
            comment "Text Fragment: holds text data." layout(-1065, 200, 400, 120) ed {"FontSize": 12}
            hub = connector() ed {"ConnectorName": "Breakdown"}
            a = JN_Foundation() comment "hello"
            """)
        nodes = self.nodes(doc)
        self.assertEqual(nodes["box"]["kind"], "comment")
        self.assertEqual(nodes["box"]["layout"], {"x": -1065, "y": 200, "w": 400, "h": 120})
        self.assertEqual(nodes["hub"]["ed"], {"ConnectorName": "Breakdown"})
        self.assertEqual(nodes["a"]["comment"], "hello")

    def test_tabs_or_spaces_not_both(self):
        self.ok("joint /Game/JM_Test\na = JN_Foundation()\n\tDF_Sequence()\n\t\tDF_Sustain()\n")
        messages = self.fails("joint /Game/JM_Test\na = JN_Foundation()\n\tDF_Sequence()\n  b = DF_Sustain()\n", "indents with spaces")
        self.assertEqual(sum(1 for item in messages.items if item["line"] == 4), 1, messages.format())

    def test_unknown_class(self):
        self.fails("""
            joint /Game/JM_Test
            a = DF_Txt()
            """, "Did you mean")

    def test_paths(self):
        doc = self.ok("""
            joint /Game/JM_Test
            const anims = /Game/Anim
            const name = Hello
            a = DF_Montage(Montage=$anims/AM_$name)
            b = DF_Montage(Montage=/Game/Anim/AM_$name)
            c = DF_Montage(Montage=/Game/Maps/Intro:BP_Robot_C_1)
            """)
        nodes = self.nodes(doc)
        self.assertEqual(nodes["a"]["fragments"][0]["props"]["Montage"], "/Game/Anim/AM_Hello.AM_Hello")
        self.assertEqual(nodes["b"]["fragments"][0]["props"]["Montage"], "/Game/Anim/AM_Hello.AM_Hello")
        self.assertEqual(nodes["c"]["fragments"][0]["props"]["Montage"], "/Game/Maps/Intro.Intro:PersistentLevel.BP_Robot_C_1")


class ObjectTests(Case):
    def test_object_with_slot_and_ids(self):
        self.write("_dsl/vocab.jdsl", """
            object Wait(seconds: number):
              DF_Sustain(Duration=$seconds)

            object Beat(wait: bool = true):
              $id.seq = DF_Sequence()
                slot
                if $wait and not last(Wait):
                  $id.end = DF_Sustain(Duration=1)
            """)
        doc = self.ok("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            hello = Beat()
              DF_Text(Text="a")
              Wait(2)
            bye = Beat()
              DF_Text(Text="b")
            """)
        nodes = self.nodes(doc)
        self.assertEqual(self.tree(nodes["hello"]), ["hello", ["hello.seq", ["hello.df_text"], ["hello.wait"]]])
        self.assertEqual(self.tree(nodes["bye"]), ["bye", ["bye.seq", ["bye.df_text"], ["bye.end"]]])
        self.assertIn(("hello", "Out", "bye", "In"), self.links(doc))

    def test_object_that_makes_a_node(self):
        self.write("_dsl/vocab.jdsl", """
            object Fork(yes: node, no: node):
              $id = JN_Foundation()
                $id.branch = DF_Branching()
                  :True -> $yes
                  :False -> $no
            """)
        doc = self.ok("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            pick = Fork(a, b)

            a = JN_Foundation()
            b = JN_Foundation()
            """)
        self.assertEqual(self.tree(self.nodes(doc)["pick"]), ["pick", ["pick.branch"]])
        self.assertIn(("pick.branch", "True", "a", "In"), self.links(doc))

    def test_constants_belong_to_their_file(self):
        self.write("_dsl/vocab.jdsl", """
            const anims = /Game/Anim
            object Pose(name: name):
              DF_Montage(Montage=$anims/AM_$name)
            """)
        text = """
            joint /Game/JM_Test
            import "vocab.jdsl"
            %s
            a = Pose(Hello)
            """
        doc = self.ok(text % "")
        self.assertEqual(self.nodes(doc)["a"]["fragments"][0]["props"]["Montage"], "/Game/Anim/AM_Hello.AM_Hello")
        self.fails(text % "const anims = /Other", "override const anims")
        doc = self.ok(text % "override const anims = /Other")
        self.assertEqual(self.nodes(doc)["a"]["fragments"][0]["props"]["Montage"], "/Other/AM_Hello.AM_Hello")

    def test_override_object(self):
        self.write("_dsl/vocab.jdsl", """
            object Wait(seconds: number):
              DF_Sustain(Duration=$seconds)
            """)
        self.fails("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            object Wait(seconds: number):
              DF_Sustain(Duration=1)
            """, "override object")
        doc = self.ok("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            override object Wait(seconds: number):
              DF_Sustain(Duration=7)
            a = Wait(1)
            """)
        self.assertEqual(self.nodes(doc)["a"]["fragments"][0]["props"]["Duration"], 7)

    def test_made_names_and_lists(self):
        self.write("_dsl/vocab.jdsl", """
            object Participant(tag: tag) -> participant:
              $id = DF_Participant(ParticipantTag=$tag)

            object Speak(*who: participant):
              DF_Speakers(Speakers=[for s in $who: @$s])
            """)
        doc = self.ok("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            manager
              alice = Participant(Game.Alice)
              bob = Participant(Game.Bob)
            a = Speak(alice, bob)
            """)
        props = self.nodes(doc)["a"]["fragments"][0]["props"]
        self.assertEqual(props["Speakers"], [{"Node": {"$node": "alice"}}, {"Node": {"$node": "bob"}}])
        self.fails("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            a = Speak(carol)
            """, "[carol] is not a participant")

    def test_unknown_object_message(self):
        self.fails("""
            joint /Game/JM_Test
            a = Tip("x")
            """, "unknown object or class [Tip]")

    def test_block_without_slot(self):
        self.write("_dsl/vocab.jdsl", """
            object Wait(seconds: number):
              DF_Sustain(Duration=$seconds)
            """)
        self.fails("""
            joint /Game/JM_Test
            import "vocab.jdsl"
            a = Wait(1)
              DF_Text(Text="x")
            """, "has no `slot`")


VOCABULARY = """
object Text(text: text):
  $id = DF_Text(Text=$text)

object Line(route: route = none, text: text = none, wait: bool = true):
  $id.seq = DF_Sequence()
    $id.who = DF_Speakers(Speakers=[for s in $route.from: @$s])
    if $text:
      $id.text = DF_Text(Text=$text)
    slot
    if $wait and not has(Choice) and not last(Wait):
      $id.wait = DF_Sustain(Duration=0)

object Wait(seconds: number):
  DF_Sustain(Duration=$seconds)

object Participant(tag: tag) -> participant:
  $id = DF_Participant(ParticipantTag=$tag)

object Vote(countdown: number = none):
  $id = DF_Vote(Countdown=$countdown)
    slot

object Select(text: text):
  $id = DF_Select()
    $id.text = DF_Text(Text=$text)

object Emote(who: participant, name: name):
  DF_Montage(Montage=/Game/AM_$name)

object And():
  $id = DF_And()
    slot
object Or():
  $id = DF_Or()
    slot
object Not():
  $id = DF_Not()
    slot

syntax top, block Said: who:participant+ ["->" to:participant+] ":" [text:text]
  = Line(who -> to, text)
syntax top Narration: text:text
  = Line(text=text)
syntax block in Said MoreText: text:text
  = Text(text)
syntax block in Said Choice: "-" text:text ["->" target:node]
  = Select(text) -> target
  group Vote()
syntax block in Said Act: "*" anim:name "*"
  = Emote(parent.who, anim)

syntax value Seconds: n:number "s" = n
syntax value Percent: n:number "%" = n / 100
syntax value Half: half"" n:number = n / 2

syntax operator All: a "&&" b = And(a, b) precedence 2
syntax operator Any: a "||" b = Or(a, b) precedence 1
syntax operator Negate: "!" a = Not(a) precedence 3
"""


class FormTests(Case):
    def setUp(self):
        super().setUp()
        self.write("_dsl/talk.jdsl", VOCABULARY)

    def doc(self, body):
        return self.ok("joint /Game/JM_Test\nimport \"talk.jdsl\"\nmanager\n  robot = Participant(Game.Robot)\n  you = Participant(Game.You)\n" + textwrap.dedent(body))

    def test_said_with_block_and_scoped_forms(self):
        doc = self.doc("""
            hello = robot -> you:
              *Hello*
              "Hello!"
              Wait(2s)
            bye = robot: "Bye." wait=false
            """)
        nodes = self.nodes(doc)
        self.assertEqual(self.tree(nodes["hello"]), ["hello", ["hello.seq", ["hello.who"], ["hello.emote"], ["hello.text-2"], ["hello.wait-2"]]])
        seq = nodes["hello"]["fragments"][0]["fragments"]
        self.assertEqual(seq[1]["props"]["Montage"], "/Game/AM_Hello.AM_Hello")
        self.assertEqual(seq[3]["props"]["Duration"], 2)
        self.assertEqual(self.tree(nodes["bye"]), ["bye", ["bye.seq", ["bye.who"], ["bye.text"]]])
        self.assertIn(("hello", "Out", "bye", "In"), self.links(doc))

    def test_choices_group_in_a_vote(self):
        doc = self.doc("""
            ask = robot: "Soup or salad?"
              - "Soup" -> soup
              - "Salad" -> salad

            soup = robot: "Soup."
            salad = robot: "Salad."
            """)
        nodes = self.nodes(doc)
        self.assertEqual(self.tree(nodes["ask"]), ["ask", ["ask.seq", ["ask.who"], ["ask.text"], ["ask.vote", ["ask.select", ["ask.select.text"]], ["ask.select-2", ["ask.select-2.text"]]]]])
        self.assertIn(("ask.select", "Out", "soup", "In"), self.links(doc))
        self.assertIn(("ask.select-2", "Out", "salad", "In"), self.links(doc))
        self.assertNotIn(("ask", "Out", "soup", "In"), self.links(doc))

    def test_choices_under_a_written_vote(self):
        doc = self.doc("""
            ask = robot: "Soup or salad?"
              Vote(countdown=10)
                - "Soup" -> soup
            soup = Narration
            """.replace("soup = Narration", 'soup = "Soup."'))
        vote = self.nodes(doc)["ask"]["fragments"][0]["fragments"][2]
        self.assertEqual(vote["props"], {"Countdown": 10})
        self.assertEqual(self.tree(vote), ["ask.vote", ["ask.vote.select", ["ask.vote.select.text"]]])

    def test_scoped_form_outside_its_scope(self):
        self.fails("""
            joint /Game/JM_Test
            import "talk.jdsl"
            a = JN_Foundation()
              - "Soup" -> a
            """, "no statement or form")

    def test_narration(self):
        doc = self.doc("""
            intro = "A quiet signal."
            """)
        self.assertEqual(self.tree(self.nodes(doc)["intro"]), ["intro", ["intro.seq", ["intro.who"], ["intro.text"], ["intro.wait"]]])

    def test_values(self):
        doc = self.doc("""
            a = Wait(50%)
            b = Wait(half"3")
            """)
        nodes = self.nodes(doc)
        self.assertEqual(nodes["a"]["fragments"][0]["props"]["Duration"], 0.5)
        self.assertEqual(nodes["b"]["fragments"][0]["props"]["Duration"], 1.5)
        self.fails('joint /Game/JM_Test\nimport "talk.jdsl"\na = Wait(2min)\n', "suffix [min]")

    def test_condition_lines(self):
        doc = self.doc("""
            check = JN_Foundation()
              DF_IsDay() && !(DF_IsLate() || DF_IsDay())
                DF_Sustain(Duration=1)
            """)
        tree = self.tree(self.nodes(doc)["check"])
        self.assertEqual(tree, ["check", ["check.and", ["check.and.df_isday"], ["check.and.not", ["check.and.not.or", ["check.and.not.or.df_islate"], ["check.and.not.or.df_isday"]]], ["check.and.df_sustain"]]])

    def test_non_dialogue_forms(self):
        self.write("_dsl/states.jdsl", """
            object OnEvent(event: tag):
              $id = DF_Event(Tag=$event)
            syntax block Transition: "on" event:tag "->" target:node
              = OnEvent(event) -> target
            """)
        doc = self.ok("""
            joint /Game/JM_Test
            import "states.jdsl"
            idle = JN_Foundation()
              on Game.Noise -> alert

            alert = JN_Foundation()
              on Game.Calm -> idle
            """)
        self.assertIn(("idle.onevent", "Out", "alert", "In"), self.links(doc))
        self.assertIn(("alert.onevent", "Out", "idle", "In"), self.links(doc))

    def test_ambiguous_forms(self):
        self.write("_dsl/two.jdsl", """
            object E(t: text):
              DF_Text(Text=$t)
            syntax block One: x:text = E(x)
            syntax block Two: y:text = E(y)
            """)
        self.fails("""
            joint /Game/JM_Test
            import "two.jdsl"
            a = JN_Foundation()
              "hi"
            """, "fits the forms One and Two")

    def test_parent_needs_in(self):
        self.write("_dsl/bad.jdsl", """
            object E(t: text):
              DF_Text(Text=$t)
            syntax block Bad: "*" x:text = E(parent.who)
            """)
        self.fails("""
            joint /Game/JM_Test
            import "bad.jdsl"
            """, "only a form with `in <Form>`")

    def test_forms_need_their_import(self):
        self.fails("""
            joint /Game/JM_Test
            a = JN_Foundation()
            hello = robot: "Hi"
            """, "no statement or form")


class AnalyzeTests(FormTests):
    """analyze (API 3): what editors show of a file."""

    def test_references_hints_places_and_made_names(self):
        import joint_dsl
        path = self.write("JM_Analyze.jdsl", """
            joint /Game/JM_Analyze
            import "talk.jdsl"
            const pause = 2
            manager
              robot = Participant(Game.Robot)
            hello = robot: "Hello!"
              Wait($pause)
            bye = robot: "Bye."
            """)
        result = joint_dsl.analyze_file(path, self.catalog)
        self.assertTrue(result["ok"], result["messages"])
        self.assertEqual(result["apiVersion"], 3)
        mine = [ref for ref in result["references"] if ref["file"] == os.path.abspath(path)]
        kinds = {(ref["kind"], ref["name"], ref["line"]) for ref in mine}
        self.assertIn(("object", "Participant", 5), kinds)
        self.assertIn(("form", "Said", 6), kinds)
        self.assertIn(("object", "Wait", 7), kinds)
        self.assertIn(("const", "pause", 7), kinds)
        const = next(ref for ref in mine if ref["kind"] == "const")
        self.assertEqual(const["target"]["line"], 3)
        wait = next(ref for ref in mine if ref["kind"] == "object" and ref["name"] == "Wait")
        self.assertTrue(wait["target"]["file"].endswith("talk.jdsl"))

        flows = {hint["id"]: [t["to"] for t in hint["targets"]] for hint in result["hints"] if hint["kind"] == "flow"}
        self.assertEqual(flows["hello"], ["bye"])
        self.assertEqual(flows["bye"], [])
        params = [(hint["line"], hint["name"]) for hint in result["hints"] if hint["kind"] == "param"]
        self.assertIn((5, "tag"), params)
        self.assertIn((7, "seconds"), params)
        ids = [hint["id"] for hint in result["hints"] if hint["kind"] == "id"]
        self.assertIn("hello.wait-2", ids)   # Line names $id.wait itself

        places = {line["line"]: (line["place"], line["parent"]) for line in result["lines"]}
        self.assertEqual(places[5], ("manager", "manager"))
        self.assertEqual(places[6][0], "top")
        self.assertEqual(places[7], ("block", "Said"))
        self.assertEqual(result["made"]["participant"], ["robot"])
        self.assertEqual(result["sourceMap"]["hello"]["line"], 6)
        self.assertIn(("const", "pause"), {(d["kind"], d["name"]) for d in result["definitions"]})


class ConvertTests(FormTests):
    """The converter (I6): a compiled document back to the shortest text the vocabularies give, the same graph."""

    def convert(self, body, extra=""):
        if extra:
            self.write("_dsl/extra.jdsl", extra)
        imports = ["talk.jdsl"] + (["extra.jdsl"] if extra else [])
        document = self.doc(body) if not extra else self.ok(
            "joint /Game/JM_Test\nimport \"talk.jdsl\"\nimport \"extra.jdsl\"\nmanager\n  robot = Participant(Game.Robot)\n"
            "  you = Participant(Game.You)\n" + textwrap.dedent(body))
        from jdsl.convert import convert_document
        catalog = jt.Catalog.load(self.catalog, self.scripts)
        path = os.path.join(self.scripts, "JM_Converted.jdsl")
        text, differences = convert_document(document, catalog, path, imports)
        self.assertEqual(differences, [], text)
        return text

    def test_forms_come_back(self):
        text = self.convert("""
            hello = robot -> you:
              *Hello*
              "Hello!"
              Wait(2s)
            bye = robot: "Bye." wait=false
            ask = robot: "Soup or salad?"
              - "Soup" -> soup
              - "Salad" -> salad

            soup = robot: "Soup."
            salad = robot: "Salad."
            """)
        self.assertIn("hello = robot:", text)
        self.assertIn("* Hello *", text)
        self.assertNotIn("select", text)
        self.assertIn('robot: "Bye." wait=false', text)
        self.assertIn('- "Soup" -> soup', text)
        self.assertIn("Wait(2)", text)
        self.assertNotIn("DF_Sequence", text)

    def test_classes_without_objects_stay_class_lines(self):
        text = self.convert("""
            pick = JN_Foundation()
              DF_Branching()
                DF_IsDay()
                :True -> day
                :False -> night
            day = robot: "Day."
            night = robot: "Night."
            """)
        self.assertIn("DF_Branching()", text)
        self.assertIn(":True -> day", text)

    def test_named_links_and_notes_come_back(self):
        text = self.convert("""
            note "The greeting"
            hello = robot: "Hello."
            ask = robot: "Soup?"
              - "Yes" -> soup
              - "No" -> bye

            soup = robot: "Soup."
            -> bye as "Goodbye"

            bye = robot: "Bye."
            """)
        self.assertIn('note "The greeting"', text)
        self.assertIn('-> bye as "Goodbye"', text)
        self.assertNotIn("connector", text)

    def test_rest_params_repeat(self):
        text = self.convert("""
            both = JN_Foundation()
              Both(robot, you)
            """, extra="""
            object Both(*who: participant):
              $id = DF_Speakers(Speakers=[for w in $who: @$w])
            """)
        self.assertIn("Both(robot, you)", text)

    def test_an_error_line_names_its_top_level_node(self):
        # A line the compiler refuses (ex, it fits two forms: Said and a project's bark line) has no node name in the
        # message; the converter finds the node from the line, and writes that node another way on the next attempt.
        from jdsl.convert import tops_at_lines

        class Converter:
            names = {"n1": "hello", "n2": "ouch"}
            tops = [("n1", object()), ("n2", object())]

        text = "joint /Game/JM_Test\n\nhello = robot: \"Hi\"\n  Wait(2)\nouch = speaker: \"Ow!\"\n"
        self.assertEqual(tops_at_lines(Converter, text, "X.jdsl:5:1: error: this line fits the forms Said and BarkLine."), {"n2"})
        self.assertEqual(tops_at_lines(Converter, text, "X.jdsl:4:3: error: something"), {"n1"})
        self.assertEqual(tops_at_lines(Converter, text, "X.jdsl:1:1: error: something"), set())


class AdoptTests(FormTests):
    """convert --adopt (grammar 4.2): the document the file compiles to, with the guid of the asset's node each node was made from."""

    def asset_export(self, body):
        """A compiled document as the export of an asset made in the editor: ids like `DF_Text_00000003`, a guid on every node."""
        from jdsl.adopt import walk
        document = self.doc(body)
        renames, count = {}, 0
        for graph in document["graphs"]:
            for node in walk(graph["nodes"]):
                if node.get("kind", "node") == "manager":
                    continue
                count += 1
                renames[node["id"]] = "%s_%08X" % (node.get("class", node.get("kind", "node")).rsplit(".", 1)[-1], count)
                node["guid"] = "%032X" % (0xA000 + count)

        def rename(value):
            if isinstance(value, dict):
                if set(value) == {"$node"}:
                    return {"$node": renames.get(value["$node"], value["$node"])}
                return {key: rename(item) for key, item in value.items()}
            if isinstance(value, list):
                return [rename(item) for item in value]
            return value

        for graph in document["graphs"]:
            for node in walk(graph["nodes"]):
                node["id"] = renames.get(node["id"], node["id"])
                if "props" in node:
                    node["props"] = rename(node["props"])
                if "wraps" in node:
                    node["wraps"] = [renames.get(item, item) for item in node["wraps"]]
            for link in graph.get("links", []):
                link["from"], link["to"] = renames.get(link["from"], link["from"]), renames.get(link["to"], link["to"])
        return document

    def adopt(self, export):
        from jdsl.adopt import adopt_document
        from jdsl.convert import convert_document
        catalog = jt.Catalog.load(self.catalog, self.scripts)
        path = os.path.join(self.scripts, "JM_Adopted.jdsl")
        converted = {}
        text, differences = convert_document(export, catalog, path, ["talk.jdsl"], True, out=converted)
        self.assertEqual(differences, [], text)
        return text, adopt_document(converted["compiled"], export, converted["names"], catalog)

    def test_every_node_keeps_its_guid(self):
        from jdsl.adopt import walk
        export = self.asset_export("""
            hello = robot -> you:
              "Hello!"
              Wait(2s)
            ask = robot: "Soup or salad?"
              - "Soup" -> soup
              - "Salad" -> salad

            soup = robot: "Soup."
            salad = robot: "Salad."
            """)
        text, (document, problems) = self.adopt(export)
        self.assertEqual(problems, [])
        self.assertIn("hello = robot", text)

        by_guid = {node["guid"]: node for graph in export["graphs"] for node in walk(graph["nodes"]) if node.get("guid")}
        adopted = [node for graph in document["graphs"] for node in walk(graph["nodes"]) if node.get("guid")]
        self.assertEqual(sorted(node["guid"] for node in adopted), sorted(by_guid), "every node of the asset, once")
        for node in adopted:
            source = by_guid[node["guid"]]
            self.assertEqual(node.get("class"), source.get("class"), node["id"])
            if "$node" not in json.dumps(source.get("props")):
                self.assertEqual(writer_plain(node.get("props")), writer_plain(source.get("props")), node["id"])
        # The line that says "Soup." is the asset's soup node.
        soup = next(node for node in adopted if node["id"] == "soup")
        self.assertIn("Soup.", json.dumps(by_guid[soup["guid"]]))

    def test_a_node_no_link_reaches_with_a_twin_is_not_adopted(self):
        export = self.asset_export("""
            hello = robot: "Hello."

            lone = JN_Foundation()
            twin = JN_Foundation()
            """)
        text, (document, problems) = self.adopt(export)
        self.assertIsNone(document)
        self.assertTrue(any("another node is like it" in problem for problem in problems), problems)

    def test_cli_writes_the_adopt_document(self):
        export = self.asset_export("""
            hello = robot: "Hello."
            """)
        source = os.path.join(self.scripts, "JM_Export.joint.json")
        with open(source, "w", encoding="utf-8") as file:
            file.write(jt.to_canonical_text(export))
        out = os.path.join(self.scripts, "JM_Adopted.jdsl")
        adopt = os.path.join(self.scripts, "JM_Adopted.adopt.joint.json")
        code = joint_dsl.main(["--catalog", self.catalog, "convert", source, "--out", out, "--import", "talk.jdsl", "--adopt", adopt])
        self.assertEqual(code, 0)
        written = jt.load_json(adopt)
        self.assertTrue(all(node.get("guid") for node in written["graphs"][0]["nodes"] if node.get("kind", "node") == "node"))


def writer_plain(props):
    from jdsl.compare import plain
    return plain(props or {})


class NoteAndNamedLinkTests(Case):
    """`note "..."` (a comment box around the lines after it) and named links (`a -> b as "Name"`, a pair of connectors)."""

    def test_note_wraps_the_rest_of_its_paragraph(self):
        doc = self.ok("""
            joint /Game/JM_Test
            a = JN_Foundation()
            note "The middle"
            b = JN_Foundation()
            c = JN_Foundation()

            d = JN_Foundation()
            box = comment "By hand" wraps(a, d)
            """)
        nodes = self.nodes(doc)
        self.assertEqual(nodes["b.note"]["wraps"], ["b", "c"])
        self.assertEqual(nodes["b.note"]["comment"], "The middle")
        self.assertEqual(nodes["box"]["wraps"], ["a", "d"])
        # The note doesn't break the paragraph: a -> b -> c.
        self.assertIn(("a", "Out", "b", "In"), self.links(doc))
        self.assertIn(("b", "Out", "c", "In"), self.links(doc))

    def test_note_needs_lines(self):
        self.fails("""
            joint /Game/JM_Test
            a = JN_Foundation()

            note "Nothing under"
            """, "goes around nothing")

    def test_wraps_needs_top_level_nodes(self):
        self.fails("""
            joint /Game/JM_Test
            a = JN_Foundation()
              t = DF_Text(Text="x")
            box = comment "x" wraps(t)
            """, "not a node at the top")

    def test_named_link_is_a_pair_of_connectors(self):
        doc = self.ok("""
            joint /Game/JM_Test
            a = JN_Foundation()
            -> end as "Finish"
            b = JN_Foundation()
            b -> end as "Finish"

            end = JN_Foundation()
            """)
        nodes = self.nodes(doc)
        out = nodes["connector.finish"]
        ins = [nodes["connector.finish.in"], nodes["connector.finish.in-2"]]
        self.assertNotIn("Direction", out["ed"])
        self.assertTrue(all(node["ed"]["Direction"] == "EGPD_Input" for node in ins))
        self.assertEqual({node["ed"]["ConnectorGuid"] for node in ins + [out]}, {out["ed"]["ConnectorGuid"]})
        self.assertEqual(out["ed"]["ConnectorName"], "Finish")
        links = self.links(doc)
        self.assertIn(("connector.finish", "Out", "end", "In"), links)
        self.assertIn(("a", "Out", "connector.finish.in", "In"), links)
        self.assertIn(("b", "Out", "connector.finish.in-2", "In"), links)
        # The named link is a's way out: the paragraph doesn't link a to b.
        self.assertNotIn(("a", "Out", "b", "In"), links)

    def test_one_name_goes_to_one_place(self):
        self.fails("""
            joint /Game/JM_Test
            a = JN_Foundation()
            b = JN_Foundation()
            c = JN_Foundation()
            a -> b as "X"
            c -> a as "X"
            """, "Links of one name go to one place")


class TextKeyTests(Case):
    """`keys`: the keys Joint gives the texts written without one, written into the source."""

    SOURCE = """
        joint /Game/T/JM_Keys
        a = JN_Foundation()
          a.line = DF_Text(Text="Hello")
          a.kept = DF_Text(Text="Kept"#K1)
        """

    def keys(self, export=None):
        from jdsl import textkeys
        path = self.write("JM_Keys.jdsl", self.SOURCE)
        document, messages, _ = api.compile_with_compiler(path, self.catalog)
        self.assertIsNotNone(document, messages.format())
        return path, textkeys.missing_keys(document, path, export)

    def test_the_derived_key_of_a_text_without_one(self):
        path, keys = self.keys()
        self.assertEqual(keys, [{"line": 3, "col": 32, "key": jt.deterministic_guid_digits("/Game/T/JM_Keys|a.line|Text"),
                                 "node": "a.line", "path": "Text"}])

    def test_written_keys_compile_to_the_same_document(self):
        import joint_dsl
        path, keys = self.keys()
        self.assertEqual(joint_dsl.main(["--catalog", self.catalog, "keys", path, "--write"]), 0)
        text = read_text(path)
        self.assertIn('Text="Hello"#%s)' % keys[0]["key"], text)
        self.assertEqual(joint_dsl.analyze_file(path, self.catalog)["textKeys"], [])   # nothing more
        document = self.ok(text, name="JM_Keys.jdsl")
        self.assertEqual(self.nodes(document)["a"]["fragments"][0]["props"]["Text"], {"$text": "Hello", "key": keys[0]["key"]})

    def test_the_key_of_the_asset_wins(self):
        from jdsl import textkeys
        export = {"asset": "/Game/T/JM_Keys.JM_Keys", "graphs": [{"id": "root", "nodes": [
            {"id": "a", "fragments": [{"id": "a.line", "props": {"Text": {"$text": "Hi", "ns": "Dlg", "key": "OLD"}}}]}]}]}
        _, keys = self.keys(export)
        self.assertEqual((keys[0]["ns"], keys[0]["key"]), ("Dlg", "OLD"))
        self.assertEqual(textkeys.insert_keys('x = "Hello"', [dict(keys[0], line=1, col=12)]), 'x = "Hello"#Dlg:OLD')

    def test_paths_as_joint_names_them(self):
        from jdsl import textkeys
        document = {"asset": "/Game/X.X", "props": {"Title": {"$text": "t"}}, "graphs": [{"id": "root", "nodes": [{"id": "n", "props": {
            "Lines": [{"$text": "a"}], "ByNumber": [{"key": 1, "value": {"$text": "b"}}], "ByName": {"Hi": {"$text": "c"}},
            "Inner": {"Deeper": {"$text": "d"}}, "Ref": {"$node": "x"}}}]}]}
        self.assertEqual([(node, path) for node, path, _ in textkeys.text_places(document)],
                         [("$manager", "Title"), ("n", "Lines[0]"), ("n", "ByNumber[0]"), ("n", "ByName.Hi"), ("n", "Inner.Deeper")])

    def test_the_key_joint_derives(self):
        # The same value Joint's test Apply.AuthoredDocument pins for FJointPropertyCodec::MakeDeterministicGuid.
        self.assertEqual(jt.deterministic_guid_digits("/Game/JointScriptingTests/JM_Keys|greet.line|LocalizedText"),
                         "01725E1732F8C71ADE9AD404561DAFF2")

    def test_analyze_reports_them(self):
        import joint_dsl
        path, keys = self.keys()
        self.assertEqual(joint_dsl.analyze_file(path, self.catalog)["textKeys"], keys)


class CoreShorthandTests(Case):
    def test_value_functions(self):
        self.write("_dsl/colors.jdsl", """
            syntax value Color: color"#" r:hex2 g:hex2 b:hex2 [a:hex2] = LinearColor.FromSRGB(r, g, b, 255)
            """)
        doc = self.ok("""
            joint /Game/JM_Test
            import "colors.jdsl"
            a = DF_Joints(Where=Transform(Vector(1, 2, 3), Rotator(0, 90, 0)), Tint=color"#FF8000")
            b = DF_Joints(Where=Transform(Vector(0, 0, 200)), Tint=LinearColor(1, 0.5, 0))
            """)
        a = self.nodes(doc)["a"]["fragments"][0]["props"]
        self.assertEqual(a["Where"]["Translation"], {"X": 1, "Y": 2, "Z": 3})
        rotation = a["Where"]["Rotation"]
        self.assertAlmostEqual(float(rotation["Z"]), 0.707106781, places=6)
        self.assertAlmostEqual(float(rotation["W"]), 0.707106781, places=6)
        self.assertEqual(a["Where"]["Scale3D"], {"X": 1, "Y": 1, "Z": 1})
        self.assertEqual(a["Tint"]["R"], 1)
        self.assertAlmostEqual(float(a["Tint"]["G"]), 0.2158605, places=5)
        b = self.nodes(doc)["b"]["fragments"][0]["props"]
        self.assertEqual(b["Where"]["Rotation"], {"X": 0, "Y": 0, "Z": 0, "W": 1})
        self.assertEqual(b["Tint"], {"R": 1, "G": 0.5, "B": 0, "A": 1})

    def test_asset_folders(self):
        doc = self.ok("""
            joint /Game/JM_Test
            assets AnimMontage = /Game/Anim
            a = DF_Montage(Montage=AM_Hello)
            """)
        self.assertEqual(self.nodes(doc)["a"]["fragments"][0]["props"]["Montage"], "/Game/Anim/AM_Hello.AM_Hello")
        self.fails("""
            joint /Game/JM_Test
            assets AnimMontage = /Game/Anim
            assets AnimMontage = /Game/Other
            """, "one folder per type")


class DecompileTests(Case):
    def round_trip(self, text):
        doc = self.ok(text)
        catalog = jt.Catalog.load(self.catalog, self.scripts)
        written = writer.decompile(doc, catalog, keep_editor=True)
        again = self.ok(written, name="JM_Again.jdsl")
        for graph in doc["graphs"]:
            graph["links"] = sorted(graph["links"], key=json.dumps)
        for graph in again["graphs"]:
            graph["links"] = sorted(graph["links"], key=json.dumps)
        self.assertEqual(again, doc, written)
        return written

    def test_round_trip(self):
        written = self.round_trip("""
            joint /Game/JM_Test
            props Note="patrol"
            manager
              door = DF_Participant(ParticipantTag=Game.Door)
            patrol = JN_Foundation() layout(10, 20) comment "the gate"
              steps = DF_Sequence()
                DF_Text(Text="hi"#ABC, Style=@door)
              decide = DF_Branching()
                :True -> combat
                :"False" -> patrol
            combat = graph(in=[Start], out=[Won, Lost])
              fight = JN_Foundation()
                DF_Branching()
                  :True -> out:Won
                  :False -> out:Lost
              hub = reroute()

            j = DF_Joints(Managers={Game.A: /Game/JM_A}, Weights={1: 0.5}, Where={"Translation": {"X": 1, "Y": 0, "Z": 2}})
            box = comment "Hello" layout(1, 2, 3, 4)
            around = comment "Around" wraps(patrol, j)
            combat:Won -> j
            j -> patrol as "Back"
            """)
        self.assertIn("wraps(patrol, j)", written)
        self.assertIn("combat = graph(in=[Start], out=[Won, Lost])", written)
        self.assertIn("    :True -> combat", written)


TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.dirname(TOOLS)


def read_text(path):
    with open(path, "r", encoding="utf-8-sig") as file:
        return file.read().replace("\r\n", "\n")


class EntryPointTests(Case):
    def test_compile_to_files(self):
        self.write("_dsl/vocab.jdsl", """
            object Wait(seconds: number):
              DF_Sustain(Duration=$seconds)
            """)
        path = self.write("JM_A.jdsl", """
            joint /Game/JM_A
            import "vocab.jdsl"
            a = Wait(1)
            """)
        out, messages = os.path.join(self.directory, "a.json"), os.path.join(self.directory, "m.json")
        self.assertTrue(joint_dsl.compile_to_files(path, out, messages, self.catalog))
        report = json.loads(read_text(messages))
        self.assertTrue(report["succeeded"])
        self.assertEqual(report["dependencies"], [os.path.join(self.scripts, "_dsl", "vocab.jdsl")])
        self.assertEqual(report["sourceMap"]["a.wait"]["line"], 3)
        self.assertEqual(json.loads(read_text(out))["asset"], "/Game/JM_A")

    def test_check_json(self):
        path = self.write("JM_A.jdsl", "joint /Game/JM_A\na = DF_Nothing()\n")
        result = subprocess.run([sys.executable, os.path.join(TOOLS, "joint_dsl.py"), "--catalog", self.catalog, "check", "--json", path],
                                capture_output=True, text=True, encoding="utf-8")
        report = json.loads(result.stdout)
        self.assertEqual((result.returncode, report["apiVersion"]), (1, joint_dsl.LANGUAGE_API_VERSION))
        self.assertIn("DF_Nothing", report["files"][0]["messages"][0]["message"])

    def test_vocabulary_check(self):
        path = self.write("_dsl/vocab.jdsl", """
            object Wait(seconds: number):
              DF_Sustain(Duration=$seconds)
            a = JN_Foundation()
            """)
        result = joint_dsl.check_file(path, self.catalog)
        self.assertFalse(result["ok"])
        self.assertIn("a vocabulary holds only", result["messages"][0]["message"])

    def test_new_file_templates(self):
        self.write("_dsl/_new/plain.jdsl", "# A plain graph.\njoint ${asset}\na = JN_Foundation()\n")
        open(os.path.join(self.directory, "P.uproject"), "w").close()
        templates = joint_dsl.new_templates(self.scripts)
        self.assertIn("plain", templates)
        self.assertEqual(joint_dsl.template_description(templates["plain"]), "A plain graph.")
        self.assertTrue(joint_dsl.check_file(templates["plain"], self.catalog)["ok"])


    def test_the_script_of_the_engine_tests(self):
        """Source/JointDSL/Private/Tests/JointDslTests.cpp writes this script: lines that are node comments."""
        doc = self.ok('joint /Game/JointDslTests/JM_Link\nobject Line(text: text):\n  $id = JN_Foundation() comment $text\n\n'
                      'hello = Line("Hello")\nmiddle = Line("Middle")\nbye = Line("Bye")\n')
        self.assertEqual(self.nodes(doc)["middle"]["comment"], "Middle")
        self.assertEqual(sorted(self.links(doc)), sorted([("manager", "Start", "hello", "In"), ("hello", "Out", "middle", "In"), ("middle", "Out", "bye", "In")]))
        document, messages = self.compile('joint /Game/JointDslTests/JM_Link\n\nhello = Nothing("Hello")\n')
        self.assertIsNone(document)
        self.assertEqual(messages.items[0]["line"], 3)


class JointNativeTests(unittest.TestCase):
    """The JointNative vocabulary and the example, with the catalog of a project that has JointNative (JOINT_PROJECT)."""

    def setUp(self):
        project = os.environ.get("JOINT_PROJECT", "")
        self.catalog = os.path.join(project, "JointScripts", "_schema", "joint-catalog.json")
        if not project or not os.path.isfile(self.catalog):
            self.skipTest("set JOINT_PROJECT to a project whose catalog has JointNative.")

    def test_vocabulary_and_example(self):
        for path in (os.path.join(PLUGIN, "JointScripts", "_dsl", "joint-native.jdsl"),
                     os.path.join(PLUGIN, "JointScripts", "_dsl", "_new", "dialogue.jdsl"),
                     os.path.join(PLUGIN, "JointScripts", "Examples", "JM_DslExample.jdsl")):
            result = joint_dsl.check_file(path, self.catalog)
            self.assertTrue(result["ok"], (path, result["messages"]))


class CompareTests(Case):
    def test_same_graph_with_other_ids_connectors_and_order(self):
        from jdsl.compare import compare
        catalog = jt.Catalog.load(self.catalog, self.scripts)
        mine = self.ok("""
            joint /Game/JM_Test
            manager
              p = DF_Participant(ParticipantTag=Game.P)
            a = JN_Foundation()
              DF_Sequence()
                DF_SpeakerAndListener(Speakers=[@p])
                DF_Montage(Montage=/Game/AM_A)
                DF_Text(Text="Hi")
            b = JN_Foundation()
            """)
        original = {"format": "joint-text", "version": 1, "asset": "/Game/JM_Test", "graphs": [{"id": "root", "nodes": [
            {"id": "manager", "kind": "manager", "fragments": [{"id": "P_1", "class": "/Script/T.DF_Participant", "props": {"ParticipantTag": "Game.P"}}]},
            {"id": "N_1", "class": FOUNDATION, "fragments": [{"id": "S_1", "class": "/Script/T.DF_Sequence", "fragments": [
                {"id": "M_1", "class": "/Script/T.DF_Montage", "props": {"Montage": "/Game/AM_A.AM_A"}},
                {"id": "K_1", "class": "/Script/T.DF_SpeakerAndListener", "props": {"Speakers": [{"Node": {"$node": "P_1"}}]}},
                {"id": "T_1", "class": "/Script/T.DF_Text", "props": {"Text": {"$text": "Hi", "key": "ABC"}}}]}]},
            {"id": "N_2", "class": FOUNDATION},
            {"id": "c_out", "kind": "connector", "ed": {"ConnectorGuid": "G1"}},
            {"id": "c_in", "kind": "connector", "ed": {"Direction": "EGPD_Input", "ConnectorGuid": "G1"}}],
            "links": [{"from": "manager", "fromPin": "Start", "to": "N_1", "toPin": "In"},
                      {"from": "N_1", "fromPin": "Out", "to": "c_in", "toPin": "In"},
                      {"from": "c_out", "fromPin": "Out", "to": "N_2", "toPin": "In"}]}]}
        self.assertEqual(compare(mine, original, catalog), [])
        original["graphs"][0]["nodes"][1]["fragments"][0]["fragments"][2]["props"]["Text"]["$text"] = "Hello"
        self.assertEqual(len(compare(mine, original, catalog)), 1)


class ConsistencyTests(unittest.TestCase):
    """What must agree across languages and repositories."""

    def test_language_version_is_the_format_version(self):
        source = read_text(os.path.join(PLUGIN, "Source", "JointDSL", "Private", "JointDslFormat.cpp"))
        format_version = int(re.search(r"\bFormatVersion\s*=\s*(\d+)\s*;", source).group(1))
        compatible_since = int(re.search(r"\bCompatibleSinceVersion\s*=\s*(\d+)\s*;", source).group(1))
        self.assertEqual(format_version, joint_dsl.LANGUAGE_VERSION)
        self.assertEqual(compatible_since, joint_dsl.LANGUAGE_COMPATIBLE_SINCE)
        self.assertLessEqual(joint_dsl.LANGUAGE_COMPATIBLE_SINCE, joint_dsl.LANGUAGE_VERSION)

    def test_joint_text_is_the_copy_of_joint(self):
        candidates = [os.environ.get("JOINT_PLUGIN", ""), os.path.join(os.path.dirname(PLUGIN), "Joint")]
        joint = next((os.path.join(folder, "Tools", "joint_text.py") for folder in candidates
                      if folder and os.path.isfile(os.path.join(folder, "Tools", "joint_text.py"))), None)
        if joint is None:
            self.skipTest("Joint's Tools/joint_text.py is not next to this plugin; set JOINT_PLUGIN to compare the copies.")
        self.assertEqual(read_text(os.path.join(TOOLS, "joint_text.py")), read_text(joint))


if __name__ == "__main__":
    unittest.main()
