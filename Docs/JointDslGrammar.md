# Joint DSL 문법 체계 (3판)

상태: 설계 확정, 구현 완료(I1~I6, 2026-12-10). 결정은 5절, 구현 단계와 진행은 6절에 있다.
JointDSL의 설계는 이 문서 하나다. 이전 판(0~2판)의 설계와 문법 문서는 폐기했다(2026-12-10, git 이력에만 있음). 에이전트와 스크립트를 위한 사용 안내는 `JointDslAgentGuide.md`다(설계가 아니라 이 문서의 절을 가리키는 작업 안내).

## 0. 세 단계

| 단계 | 내용 | 절 |
|---|---|---|
| 1 | **Joint의 문법.** Joint의 설계(노드, 하위 노드 트리, 핀과 링크, 서브 그래프, 매니저)를 빠짐없이 그대로 쓰는 문법이다. 어떤 Joint 그래프든 이것만으로 쓸 수 있다. | 1절 |
| 2 | **축약.** 1단계를 짧게 쓰는 방법이다. 코어가 정한 일반 축약 규칙과, 어휘가 정의하는 `object`(이름 → 하위 트리)와 `syntax`(줄 모양 → `object` 호출)가 있다. 무엇을 쓰든 결과는 항상 1단계의 트리다. | 2절 |
| 3 | **기존 그래프 표현.** 1·2단계 규칙만으로 기존 대화(JointNative 대화, 쇼케이스 32개, 게임 프로젝트의 바크)를 모두 쓴다. 대화에 필요한 것은 모두 어휘(JointNative, 프로젝트)에 있고, 코어에는 없다. | 3절 |

원칙:

- **코어는 대화를 모른다.** 코어가 아는 클래스는 Joint 자신의 것(`JN_Foundation`)뿐이고, 어휘의 오브젝트 이름(`Line`, `Vote` 등)은 하나도 모른다.
- **축약은 1단계를 바꾸지 않는다.** 축약이 맞지 않는 곳은 1단계로 쓰고, 둘은 자유롭게 섞인다. 축약에 예외 규칙을 덧붙이지 않는다.
- **들여쓰기가 곧 부착이다.** 어떤 줄이 어디에 붙는지는 들여쓰기만 정한다.

### 0.1 Joint와 일대일 대응

JointDSL은 Joint의 하위 노드(fragment) 기반 구조, 즉 노드 아래의 하위 노드 트리, 핀과 링크, 다른 노드를 가리키는
참조, 서브 그래프, 매니저를 그대로 언어로 옮긴 것이다. 가능한 모든 Joint의 용례와 그래프 형태를 일대일로 표현할 수 있도록
설계했다.

- 1단계만으로 어떤 Joint 그래프든 빠짐없이 쓴다(1.9절). 쇼케이스 32개를 1단계로 내보내 다시 적용하면 바뀌는 것이 없다.
- 2단계는 쓰는 양만 줄인다. 무엇을 쓰든 결과는 1단계의 트리이므로, 축약이 표현력을 늘리거나 줄이지 않는다.
- 그래서 DSL로 쓸 수 없는 Joint 그래프는 없고, DSL에서 나온 결과 중 Joint가 표현하지 못하는 것도 없다.

### 0.2 Joint 기반 확장을 위한 확장점

코어가 어떤 플러그인도 모르므로, JointDSL은 Joint 위에 만든 어떤 확장이든 자기 DSL을 들이는 확장점이 된다. 대화도
JointNative 어휘(`joint-native.jdsl`)가 다른 어휘와 같은 `object`와 `syntax`로 정의한 것일 뿐이다(3.1절).

- 플러그인이나 프로젝트는 자기 노드와 하위 노드에 맞는 `object`와 `syntax`를 어휘 파일에 정의하고 `import`한다(2.2~2.4절).
- 컴파일러를 고치지 않는다. 편집기 지원(검사, 추천, hover, 그래프 뷰)은 컴파일러의 `language-info`와 `analyze`로 어휘를
  받으므로, 새 어휘에도 그대로 동작한다.
- 어휘가 맞지 않는 곳은 1단계로 쓰면 되므로, 어휘는 자주 쓰는 모양만 정의하면 된다.

```text
# my-quests.jdsl: Joint 위에 만든 퀘스트 플러그인의 어휘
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

## 1. Joint의 문법

### 1.1 Joint의 모델

| Joint | 내용 |
|---|---|
| 매니저 | Joint 그래프 에셋. 속성과 매니저 하위 노드(전체가 쓰는 것: 등장인물, 위젯 등)를 가진다. 시작 핀 `Start`가 있다. |
| 노드 | 그래프의 한 점. 클래스와 속성을 가진다. 기본 노드는 `JN_Foundation`이다. |
| 하위 노드(Fragment) | 노드나 다른 하위 노드에 붙는다. 순서가 있고, 깊이에 제한이 없다. |
| 핀 | 노드와 하위 노드가 만든다. 하위 노드는 속성에 따라 원하는 이름의 핀을 만든다(`OnUpdatePinData`). 핀은 위의 노드에 붙어 보이지만 만든 하위 노드의 것이다. |
| 링크 | 출력 핀에서 다른 노드의 입력 핀으로. |
| 서브 그래프 | composite 노드가 가진 그래프. 입구와 출구 터널이 composite 노드의 핀이 된다. |
| 노드 참조 | 속성이 다른 노드나 하위 노드를 가리킨다(`FJointNodePointer`). |
| 에디터 전용 | 코멘트 박스, 커넥터, reroute, 위치, 에디터 표시 값. 실행에는 영향이 없다. |

1단계 문법은 이 표의 각 줄을 하나씩 그대로 쓴다. 텍스트 형식(joint-text, `JointTextFormat.md`)과 1:1이다.

### 1.2 파일

```text
joint /Game/Quest/JM_Patrol          # 에셋. 첫 줄
import "joint-native.jdsl"           # 정의(2단계)를 가져온다
const door_tag = Game.Door           # 이름 붙은 값($door_tag)
props Note="patrol of the gate"      # 매니저 에셋의 속성
```

### 1.3 노드와 하위 노드

```text
id = Class(Prop=value, ...)
  child = Class(...)
    grandchild = Class(...)
  Class(...)
```

- 최상위 줄은 노드, 들여 쓴 줄은 바로 위 줄에 붙는 하위 노드다. 들여쓰기는 공백이나 탭이고, 칸 수는 자유다(위 줄보다 깊으면 하위). 한 파일 안에서 공백과 탭을 섞으면 그 줄에서 오류다(A8). 쓴 순서가 하위 노드의 순서다.
- `id`는 문서 전체에서 하나다. 노드의 guid는 `에셋|id`에서 나오므로 **id가 곧 노드의 정체성**이다.
- 매개변수는 속성이고, 이름으로 쓴다(`Duration=2`). 이름에 공백이 있으면 따옴표로 쓴다(`"Play Rate"=1.2`).
- `Class`는 카탈로그의 클래스 이름이다(짧은 이름은 2.1절).

### 1.4 매니저

```text
manager
  guard = DF_Participant(ParticipantTag=Game.Guard)
  door  = DF_Participant(ParticipantTag=Game.Door)
```

### 1.5 핀과 링크

```text
start -> patrol                  # 매니저의 Start 핀에서
patrol:Out -> open:In            # 노드의 핀
decide:True -> open              # 하위 노드가 만든 핀(출발은 그 하위 노드의 id)
brk:"On Break" -> ouch           # 공백이 있는 핀 이름
deep:"Option#1" -> d             # 같은 이름의 핀이 여럿이면 #순서

decide = DF_Branching()          # 블록 안: 위 줄(주인)의 핀에서 나가는 링크
  :True -> open
  :False -> patrol
```

- 링크는 최상위에 쓰거나, 주인의 블록 안에 `:Pin -> target`으로 쓴다.
- 핀은 하위 노드의 코드가 속성에서 계산한다. 그래서 오프라인 검사는 배치 직후의 핀만 안다. 그 밖의 핀은 엔진의 `validate`가 확인하고, 오프라인 검사는 정보로만 알린다.
- 적용기는 노드와 속성을 먼저 만들고 링크를 나중에 잇는다. 그래서 속성에서 생기는 핀도 링크할 때는 이미 있다.
- 출력 핀 하나에는 링크가 하나다. Joint의 스키마는 출력 핀에 새 링크를 이으면 그 핀의 다른 링크를 끊는다. 그래서 한 핀에서 두 곳으로 가는 문서는 컴파일 오류다(여러 곳으로 가려면 한 노드로 잇고 그 노드에서 나눈다).
- **이름 붙은 링크** `a -> b as "Hub"`(2026-12-10): 링크가 커넥터 한 쌍으로 만들어진다. `a`에서 들어가는 커넥터(`connector.hub.in`, `Direction` = `EGPD_Input`)와 `b`로 나가는 커넥터(`connector.hub`)가 같은 `ConnectorGuid`(에셋, 그래프, 이름에서 만든 값)와 `ConnectorName`을 가진다. 한 그래프에서 같은 이름의 링크는 모두 같은 곳으로 가고, 나가는 커넥터를 함께 쓴다(다른 곳이면 오류). 블록 안의 `:Pin -> x as "Hub"`, 문단의 `-> x as "Hub"`도 같다. 이름 붙은 링크는 그 줄의 나가는 길이므로 문단을 잇지 않는다. 커넥터를 직접 쓰는 1단계 형태(`hub = connector() ed {...}`, 1.8절)도 그대로 쓸 수 있다.

### 1.6 서브 그래프

```text
combat = graph(in=[Start], out=[Won, Lost])
  fight = JN_Foundation()
  in -> fight
  fight -> out:Won

combat:Won -> reward
```

- `graph(...)`는 composite 노드다. 블록이 서브 그래프의 내용이고, 그 안의 `in`과 `out`이 입구와 출구 터널이다.

### 1.7 값

| 쓴 것 | 값 |
|---|---|
| `"text"`, `"text"#KEY`, `"text"#NS:KEY` | 문자열, 텍스트(FText). 키를 쓰면 그 번역 키 |
| `42`, `0.25`, `true`, `false`, `none` | 숫자(자릿수 보존), 불, 없음(속성을 쓰지 않음 = 클래스 기본값) |
| `Word`, `Game.Tag` | 열거값, 게임플레이 태그, 이름 |
| `/Game/Path/Asset.Asset` | 에셋 경로 |
| `@id` | 노드 참조. 포인터가 받는 클래스를 검사한다. |
| `[a, b]` | 배열 |
| `{key: value}` | 맵(`TMap`). 키와 값은 타입대로 읽는다. |
| `Struct{ A=1 }`, `Class{ A=1 }` | 구조체, instanced 객체 |
| `{ "json": ... }` | 그 밖의 값을 JSON 그대로 |
| `$name` | 상수, 매개변수 |
| `$folder/AM_Hello`, `/Game/AM_$name` | 경로 잇기: 경로 상수 뒤에 `/이름`을 붙이거나, 경로 안에 `$이름`을 넣는다. 따옴표 문자열 안의 `$`는 바뀌지 않는다(그대로 문자). |

### 1.8 에디터 전용

```text
comment "Text Fragment: holds text data." layout(-1065, 200, 400, 120) ed {"FontSize": 12}
box = comment "The greeting" wraps(hello, ask)
hub = connector() ed {"ConnectorGuid": "...", "ConnectorName": "Breakdown"}
id = Class(...) layout(x, y) ed {...}
```

- 모두 생략할 수 있다. 문서가 정하지 않은 위치와 에디터 값은 에디터의 것을 유지한다(지금 규칙).
- `wraps(...)`: 코멘트 박스가 둘러싸는 최상위 노드(joint-text의 `wraps`). 위치(`layout`) 없이 쓰면 Joint가 노드를 배치한 뒤 박스를 그 노드들에 맞춘다. 내보낸 문서는 박스 안에 있는 노드를 적는다.
- 자동 배치가 링크에 놓은 reroute(`bPlacedByLayout`)는 노드가 아니라 그 링크의 일부다. joint-text는 링크의 점(`via`)으로 쓰고, DSL은 쓰지 않는다(위치처럼 생략하면 에셋의 것을 유지).

### 1.9 완전성

1단계만으로 어떤 Joint 그래프든 쓸 수 있어야 한다. 근거는 다음과 같다.

- 지금의 일반 형태(`decompile`이 쓰는 형태)가 1단계와 같은 표현력을 가진다. 쇼케이스 32개를 이 형태로 내보내 원본에 dry-run 적용한 결과가 **32/32 작업 0건**이다(2026-10-29 확인).
- 빠진 것은 서브 그래프(1.6절)와 블록 안의 링크(1.5절)다. 이 둘을 더하면 1.1절 표의 모든 줄이 문법을 갖는다. 서브 그래프는 joint-text에 있고, 쇼케이스에는 없다.

## 2. 축약

### 2.1 코어의 축약 규칙

어휘 없이 언제나 쓸 수 있는 규칙이다. 모두 대화와 상관없다.

| 축약 | 1단계로 펼친 것 |
|---|---|
| 이름 없는 줄 `Class(...)` | id가 `<부모 id>.<클래스 소문자>`다. 반복되면 `-2`, `-3`이 붙는다. 오브젝트 본문 안의 이름 없는 줄은 부모 대신 호출의 id를 쓴다(`welcome.hint`). 본문이 이름 없는 한 줄이면 그 줄이 호출의 id를 받는다. 호출 아래 블록(`slot`)의 줄도 호출의 id를 쓴다(`hello.text`). 형태가 모은 줄(`group`)은 쓰지 않은 그룹 오브젝트의 이름을 넣지 않는다(`ask.select`). 자동 id는 오브젝트가 이름으로 만드는 id(`$id.wait`)를 피한다(`hello.wait-2`). |
| 짧은 클래스 이름 `DF_Text` | `/Script/JointNative.DF_Text`. 카탈로그에서 하나로 정해질 때 |
| 기본 핀 생략 `a -> b` | 핀이 하나뿐이면 `a:Out -> b:In` |
| 최상위의 하위 노드 | 최상위에 쓴 하위 노드(또는 하위 노드를 만드는 호출)는 `JN_Foundation` 노드에 담긴다. 노드가 줄의 이름을, 하위 노드가 `<이름>.<…>`를 받는다. 오브젝트 본문에서는 이름 있는 호출 줄이 각자 노드가 되고(`$id.anyway = $who:`), 클래스 줄과 이름 없는 호출은 호출의 노드에 담긴다. |
| 문단 | 빈 줄 없이 이어진 최상위 줄은 쓴 순서대로 링크된다. 첫 문단은 `start`에서 이어진다(서브 그래프에서는 입구 핀이 하나일 때 `in`에서). 스스로 링크하는 줄 다음은 잇지 않는다. 문서의 다른 곳에 노드의 기본 출력 핀에서 나가는 링크를 쓰면(`dodge -> out:Won`), 그 링크가 문단 링크를 대신한다(출력 핀 하나에 링크 하나, 1.5절). 스스로 링크한다는 것은 노드 자신의 핀에서 나가는 링크가 있거나, 하위 노드가 언제나 가진 출력 핀(카탈로그의 핀: Select의 `Out`, Branching의 `True`/`False`)이나 번호 핀(랜덤)에서 나가는 링크가 있다는 뜻이다. 속성에서 생기는 핀(Break의 `On Break`)의 링크는 노드의 나가는 길을 바꾸지 않으므로 문단을 끊지 않는다. `-> x` 줄은 바로 위 줄을 x로 잇는다. |
| 에셋 짧은 이름 | 선언으로만 정한다(디스크를 찾지 않음, A6). ① 어휘 오브젝트가 경로 상수로 만든다(`$montages/AM_Unq_Montage_$name`). ② 타입별 폴더 선언 `assets LevelSequence = /Folder`: 그 타입 자리의 `LS_0_Button`은 `/Folder/LS_0_Button.LS_0_Button`이다. 문서마다 타입 하나에 폴더 하나다. ③ 하나씩 `const`. `/Path/Name`은 `/Path/Name.Name`이다. 에셋이 있는지는 엔진의 `validate`가 확인한다. |
| 레벨 액터 `/Game/Maps/Map:Actor` | `/Game/Maps/Map.Map:PersistentLevel.Actor` |
| 수학 값 `Vector(x, y, z)`, `Rotator(p, y, r)`, `Transform(loc, rot, scale)` | 엔진 구조체. Rotator는 쿼터니언으로 바꾼다. |
| 노트 `note "…"` | 다음 줄부터 문단 끝까지의 줄이 만든 최상위 노드를 감싸는 코멘트 박스(`comment "…" wraps(...)`). 노트 줄은 문단을 끊지 않는다. id는 감싸는 첫 노드 뒤에 `.note`(`hello.note`). 위치는 Joint가 감싸는 노드에서 정한다. 감싸는 줄이 없으면 오류. |
| 커넥터 | 커넥터는 이름 붙은 링크 `a -> b as "Hub"`로 쓴다(1.5절). 이름 없는 길은 `a -> b`로 쓴다. 그래프를 보기 좋게 하는 것은 자동 배치가 맡는다. 배치 알고리즘이 필요한 곳에 reroute 노드를 둔다(되돌아가는 링크, 노드를 가로지르는 긴 링크). 그 이상 보정하지 않는다(A4). |

### 2.2 `object`: 이름을 부르면 하위 트리

```text
# The robot's montage, by the end of its name.
# example: Pose(robot, Hello, rate=1.2)
object Pose(who: participant, name: name, rate: number = none):
  DF_PlayMontage(Montage=$montages/AM_Unq_Montage_$name, "Play Rate"=$rate, TargetParticipant=@$who)
```

- `object Name(params) [-> type]:` + 본문. 본문은 1단계 문장(과 2단계 호출)이고, 호출하면 그 본문으로 펼쳐진다.
- 펼친 결과가 무엇인지는 본문이 정한다. 노드를 만들면 최상위에서만 부를 수 있다. 하위 노드를 만들면 블록, `manager`, 최상위(2.1절의 규칙으로 노드에 담김) 어디서든 부를 수 있다.
- 부르는 쪽: `[name =] Name(args)` + 블록. `$id`는 그 이름(없으면 자동 id)이다.
- 본문의 `slot` 한 곳에 부르는 쪽의 블록이 들어간다. `slot`이 없는 오브젝트에 블록을 주면 오류다.
- 매개변수: `name`, `name: type`, `name = default`, 마지막 `*rest`. 기본값 `none`은 그 속성을 쓰지 않는다는 뜻이다. 오브젝트가 만드는 타입의 기본값(`players: players = players`)은 문서가 그 이름을 만들지 않았으면 `none`이 된다(문서가 나중에 만들면 경고).
- 타입: `participant`, `node`, `route`, `text`, `number`, `bool`, `tag`, `name`, `actor`, `asset<Class>`, `enum<E>`, `list<T>`, `map<K, V>`, `any`, 그리고 `-> type`으로 오브젝트가 만드는 타입(`style`, `players`, ...).
- 본문 안: `if` / `else`, `for x in $list:`, `for k, v in $map:`, `has(Name)`(부르는 쪽의 블록에 그 오브젝트나 형태의 줄이 있는가), `last(Name)`(블록의 마지막 줄이 그것인가). 매개변수는 id, 경로, 따옴표 핀 이름 안에서도 바뀐다(`$id:"Step $i"`).
- 같은 이름은 `override object`로만 다시 정의한다.
- **이름 범위는 정의한 파일 기준이다.** 오브젝트 본문의 `$상수`는 그 오브젝트를 정의한 파일(과 그 파일이 import한 것)의 상수다. 부르는 문서에 같은 이름의 상수가 있어도 바뀌지 않는다. 문서가 어휘의 상수를 바꾸려면 `override const montages = /…`로 명시한다. 그러면 그 어휘의 모든 오브젝트가 새 값을 쓴다(어휘의 설정값). `override` 없이 같은 이름을 정의하면 오류다.
- 지금의 `object fragment` / `object manager` 구분은 없앤다. 본문이 무엇을 만드는지로 정해진다.

### 2.3 `syntax`: 줄과 값의 모양을 정의

`syntax`는 어휘가 새 모양을 정의하는 장치다. 다른 언어처럼 **렉서와 블록 규칙은 고정**하고, 정해진 자리에서만 확장한다(A3).

| 확장 | 다른 언어의 같은 방식 | 예 |
|---|---|---|
| 줄 모양 | Ren'Py `register_statement` | `on Game.Event.Noise -> alert` |
| 범위가 있는 줄 모양 | — | `Said` 블록 안에서만 쓰는 `- "…" -> x` |
| 값 접미사 | C++ 사용자 정의 리터럴(`12s`) | `2s`, `50%`, `-30deg` |
| 태그 문자열 | Scala·JS 태그 문자열(`sql"…"`) | `color"#FF8800"`, `pos"9768 -370 212"` |
| 연산자 | Swift·Haskell 연산자 선언 | `a && !b` |

#### 정의

```text
# A choice: the players vote for one; the lines that follow each other are one vote.
# example: - "Follow the route" -> investigate
syntax block in Said Choice: "-" text:text ["->" target:node]
  = Select(text) -> target
  group Vote()
```

```text
syntax <자리> [in <Form>] <Name>: <패턴>
  = <결과> [-> <링크 대상>]
  [group <오브젝트 호출>]
  [precedence <n>]
```

| 부분 | 뜻 |
|---|---|
| 자리 | `top`(최상위 줄), `block`(블록 안의 줄), `manager`(`manager` 블록의 줄), `operator`(조건 줄의 연산자), `value`(값 자리). 여럿이면 쉼표 |
| `in <Form>` | 범위. 그 형태(또는 오브젝트)의 줄 바로 아래 블록에서만 쓸 수 있다. 같은 모양을 다른 범위에서 다르게 정의해도 충돌하지 않는다. |
| 패턴 | `"단어"`, `"기호"`(그대로), `name:type`(값을 잡음, 타입이 맞을 때만), `name:type+`(쉼표로 여러 개), `[ … ]`(생략 가능) |
| 결과 | 줄 모양은 오브젝트 호출. 값 모양은 값(2.3.3) |
| `-> target` | 결과에서 나가는 링크 |
| `group` | 이 형태의 줄이 이어지면 하나의 오브젝트 아래에 모은다. 그 오브젝트를 직접 쓰고 아래에 줄을 두었으면 모으지 않는다. |
| `precedence` | 연산자가 묶이는 순서(큰 것이 먼저) |

- 모든 줄 모양에 공통으로: 줄 앞의 `name =`, 줄 끝의 `name=value`(호출의 이름 인자), 아래 블록(호출의 블록).

#### 2.3.1 부모 줄의 값 (A9)

범위가 있는 형태(`in Said`)는 결과에서 부모 줄이 잡은 값을 `parent.<이름>`으로 읽는다.

```text
syntax block in Said Emote: "*" anim:name "*"
  = Pose(parent.who, anim)

hello = robot:
  *Hello*                 # Pose(robot, Hello)
  "Hello! Welcome to the world of Joint!"
```

- 읽을 수 있는 것은 **바로 위 부모**가 잡은 값과 부모 줄의 이름 인자다. 범위를 `in`으로 정했으므로, 컴파일러는 정의할 때 그 값이 있는지와 타입을 검사한다.
- 할아버지 이상은 읽지 않는다. 필요하면 부모 형태가 그 값을 다시 잡거나, 부모 오브젝트의 매개변수로 넘긴다.
- `in`이 없는 형태는 `parent`를 쓸 수 없다(어디에 놓일지 모르므로).

#### 2.3.2 값 접미사

```text
syntax value Seconds: n:number "s"   = n
syntax value Percent: n:number "%"   = n / 100
syntax value Degrees: n:number "deg" = n

Wait(2s)
Skip(ratio=50%)
CameraMove(..., pitch=-30deg)
```

- 렉서는 숫자 바로 뒤에 붙은 이름이나 기호(`2s`, `50%`)를 숫자와 접미사의 한 토큰으로 읽는다. 접미사의 뜻은 어휘가 정한다. 정의되지 않은 접미사는 오류다.
- 값 형태의 결과에 쓸 수 있는 계산은 A10을 따른다.

#### 2.3.3 태그 문자열 (A11)

```text
syntax value Color: color"#" r:hex2 g:hex2 b:hex2 [a:hex2] = LinearColor.FromSRGB(r, g, b, a)
syntax value Position: pos"" x:number y:number z:number     = Vector(x, y, z)

Tint(color"#FF8800")
CameraMove(at=pos"9768 -370 212")
```

- 이름 바로 뒤의 문자열(`color"…"`)은 이름과 문자열의 한 토큰이다(렉서 고정).
- 문자열 안은 **같은 패턴 문법**으로 읽는다. `color"#"`의 `"#"`는 문자열이 그 글자로 시작한다는 뜻이고, 그 뒤는 패턴이다.
- 문자열 안에서 쓰는 토큰 타입: `number`, `name`, `hex2`(16진수 두 자리), `hex`(16진수).
- 결과는 값이다. 코어가 주는 값 함수(`Vector`, `Rotator`, `Transform`, `LinearColor.FromSRGB`, `Color`)나 다른 값 형태를 부른다.
- 해석은 컴파일러가 한다. 엔진에 문자열을 그대로 넘기지 않는다. 그래야 오프라인 `check`와 편집기가 오류를 그 자리에서 보여 준다.

#### 2.3.4 값의 계산 (A10)

값 형태의 결과에서는 숫자의 사칙연산과 괄호만 쓸 수 있다(`n / 100`, `(n - 32) * 5 / 9`).

- 계산은 컴파일할 때 끝난다. 결과는 1단계의 값(숫자)이다. 실행 중의 계산이 아니다(DSL은 실행 의미를 만들지 않는다).
- 문자열 연산, 조건, 함수 정의는 없다. 그보다 복잡한 변환은 코어 값 함수가 맡고, 필요한 값 함수는 코어에 더한다.

#### 2.3.5 읽는 규칙

- **고정된 것:** 렉서(토큰 나누기), 들여쓰기·블록·이름·문단 규칙. 어휘 없이도 파일을 토큰과 줄 구조로 나눌 수 있다. 그래서 편집기의 기본 색, 접기, 오류 위치는 어휘와 상관없이 동작한다.
- **줄을 읽는 순서:** 코어 문장(`joint`, `import`, `object`, `syntax`, `manager`, `const`, ...) → `Name(...)` 호출 → 범위가 맞는 형태 → 범위 없는 형태 → 링크 줄(`a -> b`). 형태는 줄 전체와 맞아야 한다.
- 두 형태가 같은 줄에 맞으면 그 줄에서 두 이름을 보여 주는 오류다. 같은 범위의 두 형태가 겹칠 수 있으면 정의할 때 경고한다.
- 렉서는 이어진 연산자 문자(`+-*/<>=!&|~^%?`)를 한 토큰으로 읽는다. 그래서 새 연산자를 정의할 수 있다. `=`, `->`, `#`, `"`, `@`, `$`, 괄호는 코어 전용이고 형태의 첫 토큰이 될 수 없다.
- 같은 이름은 `override syntax`로만 다시 정의한다. 형태 이름은 문서에서 호출하지 않는다(`has(...)`, `in`, `override`, 메시지에만 쓴다).
- 형태는 그것을 정의한 어휘를 import한 문서에서만 쓸 수 있다. 어떤 어휘도 정의하지 않은 모양은 오류이고, 그 모양을 정의한 어휘가 있으면 알려 준다.

#### 2.3.6 넣지 않는 것

| 원하는 것 | 이유 | 대신 |
|---|---|---|
| 따옴표 없는 새 리터럴(`#FF8800`) | 렉서를 바꿔야 한다. `#`는 주석이다. | `color"#FF8800"` |
| 새 괄호 쌍(`<<…>>`, `{{…}}`) | 렉서를 바꿔야 한다. | 줄 모양 |
| `end`로 블록 닫기, 들여쓰기 규칙 바꾸기 | 블록 규칙은 코어 것이다. | 들여쓰기 |
| 여러 줄에 걸친 한 형태(`if … then` / `else` / `end`) | 형태는 한 줄과 그 블록까지다. | 머리 줄 + 범위가 있는 하위 형태 |
| 문단 규칙 바꾸기 | 코어 규칙이다. | 링크 `->` |

#### 2.3.7 예: 이것으로 쓸 수 있는 문법

```text
# Showcase
hello = robot:
  *Hello*
  "Hello! Welcome to the world of Joint!"
  Wait(2s)
welcome = hint: "Hints will be displayed like this on the screen."

# A state machine
idle = state Idle:
  on Game.Event.Noise -> alert
  after 10s -> patrol

# A quest
gather = step "Collect herbs" -> back
  needs Herb x 5
  + 100 Gold

# A timeline
intro = Beat()
  @ 0s:
    CameraOn()
  @ 1.5s:
    Show(LS_Intro)
```

### 2.4 어휘

- 어휘 파일은 `import`할 수 있는 정의 모음이다(`const`, `object`, `syntax`, `import`). 위치는 문서 옆 → 프로젝트 `JointScripts/_dsl/` → 플러그인의 `JointScripts/_dsl/` 순서로 찾는다.
- 편집기와 에이전트는 컴파일러의 `language-info`와 `analyze`에서 정의(오브젝트, 형태, 매개변수 타입, 설명, 예)를 받는다. 이것으로 색, 추천, 스니펫, hover를 만들므로, 확장은 어휘를 몰라도 된다.

## 3. 기존 그래프 표현

### 3.1 JointNative 어휘: 대화

대화는 모두 JointNative 어휘(`joint-native.jdsl`)가 2단계로 정의한다.

```text
# One beat of dialogue: who speaks to whom, then the block in the order written.
# The beat waits once at its end (see the rule below).
object Line(route: route = none, text: text = none, wait: bool = true, style: style = style, players: players = players):
  $id.seq = DF_Sequence()
    $id.who = DF_SpeakerAndListener(Speakers=[for s in $route.from: @$s], Listeners=[for l in $route.to: @$l])
    if $text:
      $id.text = DF_Text(Text=$text, TextStyleInstance=@$style)
    slot
    if $wait and not has(Skip) and not has(WaitEveryone) and not last(Wait) and not has(Choice) and not has(Vote):
      $id.wait = DF_ServerClient_WaitSkip(SkippablePlayers=@$players)

# example: greet = alice -> bob: "Hello."      (or `greet = alice:` with the text in the block)
syntax top, block Said: who:participant+ ["->" to:participant+] ":" [text:text]
  = Line(who -> to, text)

# example: intro = "A quiet signal hums through the station."
syntax top Narration: text:text
  = Line(text=text)

# example: " ... and a little pause."
syntax block in Said MoreText: text:text
  = Text(text)

syntax block in Said Choice: "-" text:text ["->" target:node]
  = Select(text) -> target
  group Vote()

syntax value Seconds: n:number "s" = n
syntax value Percent: n:number "%" = n / 100

syntax operator All: a "&&" b = And(a, b) precedence 2
syntax operator Any: a "||" b = Or(a, b) precedence 1
syntax operator Negate: "!" a = Not(a) precedence 3
```

- `alice: "Hi"`는 `alice:` 아래 첫 줄에 `"Hi"`를 쓴 것과 같다. 블록은 쓴 순서대로 시퀀스에 들어간다.
- `Line`은 하위 노드(`DF_Sequence`)를 만든다. 최상위에 쓰면 2.1절 규칙으로 `JN_Foundation`에 담기므로 `JN_Foundation(DF_Sequence(DF_SpeakerAndListener, …))`가 된다.
- **대기는 박자 끝에 한 번.** 다음 경우는 붙이지 않는다.
  - 블록이 `Wait(…)`로 끝난다.
  - 블록에 `Skip()`이 있다(원하는 곳에서 기다린다).
  - 블록에 선택지가 있다.
  - `wait=false`로 썼다.
- 근거: 쇼케이스에서 텍스트가 든 시퀀스 107개 중 92개(86%)가 이 규칙에 그대로 맞는다. 나머지 15개는 `wait=false`(8개)나 `Skip()`(7개)으로 쓴다.
- 그 밖의 오브젝트(`Participant`, `TextStyle`, `DialogueWidget`, `Text`, `Vote`, `Select`, `Wait`, `Skip`, `WaitEveryone`, `Camera*`, `Sound`, `Voice`, `Montage`, `Cinematic*`, `Widget*`, `Event`, `Random`, `Branch`, `OnServer`/`OnClient`, `JointInstance`, `PlayJoint` 등)는 지금 `joint-native.jdsl`의 정의를 2.2절 모양으로 옮긴다. 새로 `Beat()`(블록이 순서대로 재생되는 박자)를 더한다.

### 3.2 축약이 맞지 않을 때: 1단계로 감싼다

대사 박자의 노드에 직접 붙는 하위 노드(쇼케이스의 Break, JM_5의 분기)는 노드를 1단계로 쓰고, 대사를 그 안에 둔다.

```text
hello = JN_Foundation()
  robot:
    Pose(robot, Hello, rate=1.2)
    Face(robot)
    "Hello! Welcome to the world of Joint!"
    Wait(2)
    "\r\n<InlineHint.Small>You can press X to continue the dialogue.</>"
  Break(ouch)
    OnCollision($pekorobo)
```

- 들여쓰기가 실제 부착 구조다. `robot:` 줄은 `hello`에 붙는 시퀀스이고, `Break`는 `hello`에 붙는다.
- 따로 필요한 규칙이 없다. 축약과 1단계가 섞일 뿐이다.

### 3.3 프로젝트 어휘: 쇼케이스

쇼케이스의 관례는 쇼케이스 어휘가 맡는다. 예를 들어 로봇의 메시 컴포넌트 `CharacterMesh0`, 몽타주 이름 `AM_Unq_Montage_*`, 힌트 위젯과 숨김 태그다. 쇼케이스 저장소의 `JointScripts/_dsl/showcase.jdsl`이 그 어휘다.

| 오브젝트 | 펼친 것 |
|---|---|
| `ShowcaseWidget()` | `DF_DialogueWidget`, `DF_DW_Locator`, `…StartFollowingSpeakers`, `…ParticipantEventsHandler` |
| `Face(who)` | `DF_Showcase_PlayFacialAnimation` |
| `Pose(who, name, rate, wait)` | `DF_PlayMontage`(몽타주 폴더, 메시 이름) |
| `Hint(text)` | `DF_Showcase_PopUpHintWidget` { 힌트 스타일 `DF_Text`, 숨김 태그 } |
| `Tip(text, play, hold, wait)` | 힌트 하나짜리 박자(+ 레벨 시퀀스 재생·종료, 대기 또는 유지) |
| `Show(sequence)`, `ShowEnd(show)` | 플레이어를 숨기는 레벨 시퀀스, 종료 |
| `Break(to)` + `OnCollision(actor)` | `DF_Break`(+ `On Break` 핀 링크) + 충돌 조건 |
| `Ouch(who, back)` | 불평 → "Anyway!" → back으로 가는 두 노드와 링크 |

### 3.4 쇼케이스가 쓰는 것 전부

쇼케이스 32개 그래프의 패턴과, 각각을 쓰는 규칙이다. 횟수는 대략이다.

| 패턴 | 횟수 | 쓰는 규칙 |
|---|---|---|
| 대사(화자, 텍스트, 대기) | 텍스트가 든 시퀀스 107 | JointNative `Said`/`Line` |
| 대사 앞뒤의 표정·몽타주 | 표정 51, 몽타주 49 | 블록에 순서대로(`Face`, `Pose`) |
| 한 대사를 나눠 잇기 | Sustain 15 | 블록의 `Wait(…)` + 문자열 줄 |
| 화면 힌트 | 43 | 쇼케이스 `Hint`, `Tip` |
| 여러 박자에 걸친 레벨 시퀀스 | 재생 18, 종료 9 | 이름 붙여 나중에 가리킴(`debugfilm = Show(…)`, `ShowEnd(debugfilm)`) |
| 노드에 붙는 Break, 분기 | Break 10, 분기 일부 | 1단계로 감쌈(3.2절) |
| 하위 노드가 만든 핀 | `On Break`, StationFix `1·3·5·7` | 1단계 링크(1.5절), 오브젝트 본문의 링크 |
| 조건 분기 | 25 | 조건 줄(JointNative 연산자) + 조건 Fragment |
| 선택지와 투표 | 투표 12 | JointNative `Choice` |
| 참가자 여럿 | JM_5에 9명 | `const crowd = [p2, …]`(값 상수) |
| 서브 Joint | 4 | JointNative `JointInstance`, `PlayJoint`, 맵 값(1.7절) |
| 카메라 위치 | 2 | `Transform(…, Rotator(-30, -70, 0))`(2.1절) |
| 레벨 액터 | 5종 | `Map:Actor`(2.1절) |
| 에셋 경로 | 거의 모든 줄 | `assets`(2.1절), 어휘 상수 |
| 코멘트 박스 | 101 | `note`(2.1절) |
| 커넥터 | 43 | 쓰지 않음(2.1절) |
| 번역 키 | 모든 텍스트 | 쓰지 않음(4.2절) |

게임 프로젝트의 바크(예: `DM_*` 7개)는 그 프로젝트의 어휘(말풍선, 표정)로 쓴다. 2판 어휘의 `template`을 2.2절 `object`로 옮기면 된다.

### 3.5 예: `JM_Introduction` 전체

```text
joint /Game/SampleAssets/Introduction/JM_Introduction
import "joint-native.jdsl"
import "showcase.jdsl"
assets LevelSequence = /Game/SampleAssets/Introduction
assets DataTable = /Game/Global/Widgets

const pekorobo = /Game/Maps/0_Introduction:BP_JPS_Character_Pekorobo_C_1

manager
  style  = TextStyle(DT_CoolTextStyles)
  hints  = TextStyle(DT_HintTextStyles)
  robot  = Participant(JointPublicShowcase.Participant.Placeholder.1)
  widget = ShowcaseWidget()

# The robot greets the player. Touching it interrupts the line (see Ouch).
hello = JN_Foundation()
  robot:
    Pose(robot, Hello, rate=1.2)
    Face(robot)
    "Hello! Welcome to the world of Joint!"
    Wait(2)
    "\r\n<InlineHint.Small>You can press X to continue the dialogue.</>"
  Break(ouch)
    OnCollision($pekorobo)
intro = JN_Foundation()
  robot:
    Face(robot)
    "In this project, we're going to show you what you can do with <Default.SkyBlue>Joint!</>"
  Break(ouch2)
    OnCollision($pekorobo)
before = robot: "Before you start off exploring there, we'll show you the things you must know before proceed."
welcome = Tip("Hey, welcome here! Hints will be displayed like this on the screen (hints are included in the Joint Manager as a node, so check out for it if you need)")
button  = Tip("You can press this button to play the dialogue production for the section.", play=LS_0_Button)
graphs  = Tip("And you can open up the editor of the Joint Manager Asset for the production to see the actual script for the narrative...\r\nby touching it with your body like this. (or you can just open it on the details panel)", play=LS_0_JointManager1)
details = Tip("If you want to see the logic of each fragment or nodes, \r\nclick them on the graph And go to the details panel on the right side and see the node description,", play=LS_0_Fragment1)
source  = Tip("And press this button to open the blueprint (or c++ source code) for the fragment module class.", play=LS_0_Fragment1_2)
debugger = Tip("You can see the runtime playback and data more precisely with Joint Debugger on PIE (Play In Editor) session.")
  debugfilm = Show(LS_0_Debugger)
breakpoints = Tip("Select nodes and press F9 to place a breakpoint, so whenever the node gets played you can halt the playback and enter the debugging mode,")
instances = Tip("..or you can find running Joint instances for specific Joint Manager on the toolbar of the graph editor, and select the instance to enter debugging mode manually.", wait=false)
  Skip()
  ShowEnd(debugfilm)
stepping = Tip("And on the debugging session, you can press F9 to step in, F10 to step over, F11 to step over from the currently played node - just like a debugger in IDEs!", play=LS_0_Debugger_2)
hidden = Tip()
  Show(LS_0_hidden)
  Hint("+ Some of the nodes and properties of the nodes might be hidden on the graph, for the better readability of the graph. Please notice that.")
panel = Tip("This panel is placed on the left side of the level, so please check it out first before you leave.")
-> wrapup

# Back to the robot, and goodbye.
wrapup = Beat()
  ShowEnd(stepping.show)
  Wait(0.2)
  CameraOff()
basic = robot:
  Face(robot)
  Pose(robot, Asking)
  "That's basically it!"
share = robot:
  Face(robot)
  Pose(robot, Lovely)
  "If you like this project, please consider sharing this project to your friends, and fellow devs who are interested in such system!"
  Wait(3)
  "<InlineHint.Small> (that will help us a ton!)</>"
explore = robot:
  Face(robot)
  Pose(robot, Asking)
  "Now it's time to check out the maps, and start your exploration!"
goodbye = JN_Foundation() comment "Good bye animation"
  Face(robot)
  Pose(robot, Hello, rate=1.2)

# Touching the robot: it complains, then says the line again.
ouch = Ouch(robot, back=hello)

ouch2 = Ouch(robot, back=intro)
```

| | 지금(`decompile`) | 3판 |
|---|---|---|
| 줄 수 | 234 | 76, 어휘는 쇼케이스 전체가 함께 쓰는 약 90줄 |
| 해시 id(`DF_Text_3c8608a4`) | 170 | 0 |
| 번역 키 | 25 | 0 |
| JSON 값과 `ed {...}` | 7 | 0 |
| 전체 에셋 경로 | 19 | 4(머리말과 상수) |

### 3.6 대화가 아닌 그래프

```text
joint /Game/AI/JM_Patrol

manager
  guard = DF_Participant(ParticipantTag=Game.Guard)
  door  = DF_Participant(ParticipantTag=Game.Door)

patrol = JN_Foundation()
  steps = DF_Sequence()
    alarm = DF_PlayRandomChild()
      ping = DF_Sustain(Duration=1)
      pong = DF_Sustain(Duration=2)
  decide = DF_Branching()
    DF_Condition_IsParticipantValid(Participant=@door)
    :True -> open
    :False -> patrol

open = JN_Foundation()
  DF_Dummy()
```

프로젝트가 자기 형태를 정의하면 같은 그래프를 줄여 쓸 수 있다.

```text
syntax block Transition: "on" event:tag "->" target:node
  = OnEvent(event) -> target

idle = State()
  on Game.Event.Noise -> alert
alert = State()
  on Game.Event.Calm -> idle
```

## 4. 기존 에셋을 옮기기

### 4.1 두 단계

1. **1단계로 내보낸다.** 지금의 `decompile`이다. 항상 되고, 원본과 같은 그래프다.
2. **2단계로 줄인다.** 문서가 import하는 어휘의 오브젝트와 형태를 거꾸로 맞춘다. 펼친 결과가 그래프의 한 부분과 같으면 그 호출이나 형태로 쓴다. 맞지 않는 부분은 1단계로 남는다(3.2절처럼 섞임).
   - 어휘가 DSL로 정의되어 있으므로 패턴을 따로 적을 필요가 없고, 프로젝트 어휘에도 똑같이 동작한다.
   - 이름은 내용에서 짓는다(`hello`, `ouch`). 오브젝트 안의 하위 노드는 이름을 쓰지 않는다.

### 4.2 id와 번역 키

- **에셋의 노드를 그대로 옮기기(adopt, 2026-12-10 구현).** 변환은 이름을 내용에서 지으므로, 변환한 파일을 그대로 적용하면 에셋의 노드가 모두 새로 만들어진다(새 객체, 새 guid). 그러면 레벨 시퀀스의 Joint 섹션이나 다른 에셋의 노드 포인터처럼 밖에서 노드를 가리키던 것이 끊긴다. 그래서 노드마다 어느 노드에서 만들었는지를 기록해, guid를 붙인 문서를 한 번 적용한다. Joint는 guid로 노드를 찾고 id만 바꾸므로 객체, guid, 위치, 번역 키가 그대로 남는다(Joint `JointNodeRecordsPlan.md` 3.7).
  - `joint_dsl.py convert <export> --out <file>.jdsl --import <어휘>... --adopt <adopt 문서>`: 파일(키 포함)과 adopt 문서(파일이 컴파일되는 문서 + 각 노드에 원래 노드의 guid)를 쓴다.
  - 출처는 추측하지 않는다. 같은 그래프임을 증명한 짝짓기(compare: 매니저 fragment 순서, 시작부터 핀별 링크, 짝지은 노드의 fragment 순서)와 변환기가 지은 이름이 서로 맞아야 한다. 링크가 닿지 않는 노드는 같은 모양의 다른 노드가 없을 때만 순서로 짝짓고, 있으면 adopt 문서를 쓰지 않는다. 코멘트 박스는 글과 둘러싼 노드로 짝짓고, 커넥터와 reroute는 새로 만든다.
  - `Tools/AdoptAsset.ps1 -Asset <패키지> -Out <file>.jdsl [-Import ...] [-DryRun]`이 엔진까지 묶는다: export → convert --adopt → adopt 문서의 드라이런(노드·fragment의 `create`/`remove`/`replace`가 있으면 멈춤) → 적용 → 이전 연결 해제 → `.jdsl`에 연결 → 적용(노드를 만들거나 지우면 멈춤) → `status` 일치.
- **번역 키는 선택이다(A5).** `"text"#KEY`로 쓰면 그 키가 유지되고("Keys" 1번 규칙), 쓰지 않으면 적용기가 같은 노드와 같은 속성 경로에 있던 키를 유지한다(2번 규칙). 변환 도구는 키를 쓸지 고르는 선택지를 둔다.
- **편집기는 기본으로 키를 쓴다(2026-12-10 구현).** 키 정책은 두 층이다.
  - Joint(모든 joint-text 도구): 키가 없는 텍스트는 그 자리에 있던 키를 유지하고, 새 텍스트는 `MD5(패키지|노드 id|속성 경로)`의 키를 받는다(Joint `JointTextFormat.md`의 Text). 지금 키를 ns 없이 쓰면 지금 ns를 유지한다. 그래서 키를 소스에 써 넣어도 에셋은 바뀌지 않는다.
  - 컴파일러(모든 편집기): `joint_dsl.py keys FILE [--write] [--from EXPORT]`가 키 없는 텍스트마다 Joint가 줄 키를 계산해 리터럴 뒤에 `#KEY`로 쓴다. `analyze`도 같은 목록을 `textKeys`로 낸다. `--from`에 에셋을 내보낸 joint-text를 주면 에셋에 있는 키(와 ns)가 우선한다. DSL로 만들지 않은 텍스트를 키 없이 다시 쓴 경우에만 필요하다(변환 도구는 키를 쓴다). 한 리터럴이 여러 자리의 텍스트가 되면(매개변수를 두 번 쓰는 형태, 반복) 키 하나로 묶지 않도록 건너뛴다.
  - VS Code: 저장할 때 `textKeys`를 써 넣는다(설정 `jointDsl.addTextKeysOnSave`, 기본값 켬). 명령 **Add Text Keys**도 있다. 붙인 키는 접어서 보여 준다.
  - 키를 써 넣은 뒤에는 노드 이름을 바꿔도 키와 번역이 텍스트를 따라간다. 써 넣기 전에 이름을 바꾸면 Joint도 새 노드로 보고 새 키를 준다.

### 4.3 허용하는 정규화

| 정규화 | 조건 |
|---|---|
| 화자 하위 노드를 시퀀스 맨 앞으로 | 원래 위치보다 앞에 기다리는 하위 노드가 없을 때만. 있으면 그 박자는 1단계로 쓴다. |
| 클래스 기본값과 같은 속성을 쓰지 않음 | 지금 적용기 규칙(`PropsEqual`) |
| `Transform`/`Rotator`로 씀 | 다시 바꿨을 때 원래 값과 같을 때만 |
| 링크가 채우는 속성을 쓰지 않음 | 카탈로그 범주가 `Internal - Connection`인 속성(`DF_Branching`의 `TrueNode`/`FalseNode`, `DF_SimpleRandomization`의 `OutputPinNodes`)은 노드가 링크로 채우고 적용기는 무시한다. 문서는 링크만 쓰고, 비교도 링크로 한다. |
| 커넥터를 이름 붙은 링크로 바꿈 | 이름이 있는 커넥터를 거친 경로는 `a -> b as "이름"`이 되고(1.5절), 이름이 없는 커넥터는 직접 링크가 된다. 커넥터의 id와 `ConnectorGuid`는 컴파일러가 이름에서 다시 만든다. 보기 좋게 하는 것은 자동 배치의 reroute가 맡는다(A4). |
| 코멘트 박스를 노트로 바꿈 | 박스가 둘러싼 노드(`wraps`)가 한 문단의 끝 부분과 같으면 그 앞의 `note "…"`가 된다. 위치는 쓰지 않는다(에셋의 것을 유지). 그 밖의 박스는 `comment "…" wraps(...) layout(...)`이다. |

## 5. 결정

| Id | 질문 | 제안 |
|---|---|---|
| A1 | 3단계 구조(Joint의 문법 / 축약 / 기존 그래프 표현)와 원칙(코어는 대화를 모름, 축약은 1단계를 바꾸지 않음) | **결정(2026-12-10).** |
| A2 | 대사의 모양과 대기(3.1절) | **결정(2026-12-10):** 화자 줄 + 블록 = 시퀀스(화자, 블록을 쓴 순서대로). 박자 끝에 한 번 대기. |
| A3 | `syntax`의 범위 | **결정(2026-12-10):** 줄 모양, 범위가 있는 줄 모양(`in`), 값 접미사, 태그 문자열, 연산자. 렉서와 들여쓰기·블록·문단 규칙은 고정(2.3절). |
| A4 | 커넥터 | **결정(2026-12-10):** 그래프의 보기 좋음은 자동 배치에 reroute 배치 알고리즘을 더해 보정하는 데서 그친다(2.1절). 자동 배치의 reroute는 링크의 일부(`via`)다. **바꿈(2026-12-10):** 커넥터는 이름 붙은 링크(`a -> b as "Hub"`, 1.5절)로 쓴다. 컴파일러가 커넥터 한 쌍으로 바꾸고, 변환 도구가 거꾸로 바꾼다. |
| A5 | 번역 키 | **결정(2026-12-10):** 선택. 파일에 쓰면 유지되고, 안 쓰면 에셋의 키가 유지된다. VS Code는 기본으로 자동 키를 붙이고, 설정으로 끌 수 있다(4.2절). |
| A6 | 에셋 짧은 이름 | **결정(2026-12-10):** 디스크를 찾지 않고 선언으로만 정한다: 어휘 오브젝트가 경로 상수로 만든다(`$montages/AM_Unq_Montage_$name`), 타입별 폴더 선언(`assets LevelSequence = /Folder`), 하나씩 `const`. 있는지는 엔진 `validate`가 확인한다. |
| A7 | 2판까지의 옛 형태 | **결정(2026-12-10):** 받지 않는다. 3판 컴파일러는 옛 형태(`node`, `Class … as id`, `template`, `id \| …` 대본 줄, `say`, `sequence` 블록, `object fragment`/`manager`)를 읽지 않는다. 기존 `.jdsl` 파일은 에셋에서 다시 내보내 만든다(4절). 옛 파일을 변환하는 `upgrade`도 두지 않는다. |
| A8 | 탭 문자 | **결정(2026-12-10):** 공백과 탭 모두 받는다. 한 파일 안에서 섞으면 오류다(1.3절). |
| A9 | 범위가 있는 형태가 부모 줄의 값을 읽는 방법 | **결정(2026-12-10):** `parent.<이름>`으로 바로 위 부모가 잡은 값과 이름 인자만. `in`이 있는 형태만 쓸 수 있고, 정의할 때 검사한다(2.3.1). |
| A10 | 값 형태 안의 계산 | **결정(2026-12-10):** 숫자의 사칙연산과 괄호만. 컴파일할 때 끝난다. 그 밖의 변환은 코어 값 함수(2.3.4). |
| A11 | 태그 문자열의 해석 | **결정(2026-12-10):** 컴파일러가 같은 패턴 문법으로 읽는다(문자열 안의 토큰 타입 `number`, `name`, `hex2`, `hex`). 엔진에 넘기지 않는다(2.3.3). |
| A12 | 경로 잇기 | **결정(2026-12-10):** `$folder/Name`(경로 상수 뒤에 이름), 경로 안의 `$이름`. 따옴표 문자열 안의 `$`는 그대로 문자. 에셋 경로 자리의 경로 아닌 문자열은 경고(1.7절). |
| A13 | 상수의 범위 | **결정(2026-12-10):** 오브젝트 본문의 `$상수`는 정의한 파일 기준. 문서가 어휘의 상수를 바꾸려면 `override const`, 없이 같은 이름이면 오류(2.2절). |

## 6. 구현 단계

| 단계 | 내용 | 검증 |
|---|---|---|
| I1 | 1단계 완성: 블록 안의 링크, 서브 그래프(컴파일·`decompile`), 맵 값 | 단위 테스트. 서브 그래프 문서를 엔진에서 새 매니저에 적용하고 export와 왕복 비교 |
| I2 | 2단계 장치: `object` 정리(종류 구분 없앰, `has`/`last`, 최상위 하위 노드를 노드에 담기), `syntax`(줄 모양, `in` 범위와 `parent`, `group`, `operator`, 값 접미사, 태그 문자열, 값 계산), 렉서의 숫자 접미사·태그 문자열·연산자 토큰, `language-info`·`analyze` 내보내기 | 단위 테스트. 대화가 아닌 형태(`Transition`, `Step`), 범위가 다른 같은 모양, 값 형태(`2s`, `color"…"`). 모호한 형태의 오류 위치 |
| I3 | JointNative 대화를 어휘로 옮김(3.1절). 컴파일러의 `SHAPE_OBJECTS`·`CONDITION_OBJECTS`를 없앰 | 기존 파일 전부(DM_*, 예제, 쇼케이스 79개)가 같은 문서로 컴파일된다. VS Code 확장 통합 테스트가 하드코딩 없이 통과한다. |
| I4 | 코어 축약(2.1절): 에셋 이름(A6), 액터, 수학 값, `note`. Joint 자동 배치의 reroute 배치(A4). VS Code 자동 키(A5) | 단위 테스트, Joint 테스트(5.0·5.8), 확장 통합 테스트 |
| I5 | 쇼케이스 어휘와 3개 그래프(`JM_Introduction`, `JM_3_CustomFragments`, `JM_5_ParticipantFragments_5`)를 손으로 써서 엔진에서 원본과 비교(저장 안 함) | 원본과 같은 그래프(4.3절 정규화 제외) |
| I6 | 4절 변환 도구(에셋에서 3판 형태로). 쇼케이스 32개와 DM_*를 에셋에서 다시 내보냄(A7) | 32개 모두 2단계 형태로 컴파일되어 원본과 같다. DM_* `status` 0건 |

#### 진행 (2026-12-10)

컴파일러를 새로 썼다(`Tools/jdsl/`: `lexer`, `values`, `compiler`, `forms`, `writer`, `api`; `Tools/joint_dsl.py`는 진입점). 2판 컴파일러와 테스트는 지웠다. 언어 버전은 2(`LANGUAGE_VERSION`, `UJointDslFormat::FormatVersion`)이고, 2판 파일은 컴파일되지 않는다.

| 단계 | 상태 |
|---|---|
| I1 | 완료: 컴파일러와 `decompile`(블록 링크, 서브 그래프, 맵 값, 에디터 전용, 왕복 테스트). 엔진 왕복(2026-12-10): 입구 하나·출구 둘인 서브 그래프 문서를 `.jdsl`에서 새 매니저에 적용(`-Create`)하고 `status` 일치, export와 `compare` 0건, export를 `decompile`한 것도 0건. 이때 찾은 것: 출력 핀 하나에 링크 하나(1.5절)라 문단 링크가 다른 곳에 쓴 링크에 양보하도록 고쳤고, Joint는 만들기만 하는 형식(`.jdsl`)으로 `-Create`할 때 정규 문서를 다시 쓰려다 실패로 보고하던 것을 고쳤다. Joint 테스트 `Joint.Editor.Scripting.Apply.SubGraphPins`(입구·출구 둘) 추가 |
| I2 | 완료: `object`(종류 구분 없음, `has`/`last`, 최상위 하위 노드 담기, 상수의 파일 범위와 `override const`), `syntax`(줄 모양, `in`과 `parent`, `group`, 연산자, 값 접미사, 태그 문자열, 값 계산), 렉서. `analyze`는 정의(노드, 오브젝트, 형태)를 내보낸다. 참조·인레이 힌트·문단 정보는 VS Code 확장 작업과 함께 |
| I3 | 완료: `joint-native.jdsl`을 3판으로 옮김. 예제는 같은 문서로 컴파일된다(선택지 id `answer.select-1`이 `answer.select`로 바뀐 것만 다름). 바크 그래프 `DM_*` 7개와 그 프로젝트 어휘는 손으로 3판으로 옮겼고, 블록에 쓴 `DF_Sustain()`의 id(`<줄>.bubble.df_sustain` → `<줄>.df_sustain`) 말고는 같은 문서다. |
| I4 | 일부: 값 함수(`Vector`, `Rotator`(쿼터니언), `Transform`, `LinearColor`, `LinearColor.FromSRGB`, `Color`), 속성 자리의 `assets` 짧은 이름, 레벨 액터 경로, `/P/N` 경로는 완료. 2026-12-10: `note`와 `wraps(...)`(Joint: 코멘트의 `wraps`, 위치 없는 박스를 노드에 맞춤), reroute 배치(Joint: 되돌아가거나 노드를 가로지르는 링크에 자동 배치의 reroute, 링크의 `via`), 이름 붙은 링크(커넥터 한 쌍), 변환 도구의 노트·이름 붙은 링크 완료. 쇼케이스 32개를 다시 변환해 모두 같은 그래프(이름 붙은 링크 6개). VS Code 자동 키 완료(Joint의 키 규칙 + 컴파일러 `keys`/`textKeys` + 저장할 때 써 넣기). I4 완료 |
| I5 | 완료(2026-12-10): `JM_Introduction`(76줄), `JM_3_CustomFragments`(80줄), `JM_5_ParticipantFragments_5`(51줄)를 손으로 써서, 엔진이 내보낸 원본 문서와 `joint_dsl.py compare`(4.3절 정규화 후 구조 비교)로 비교했다. 셋 다 차이 0건. 원본에 있는 `\r\n` 줄바꿈은 문자열에 그대로 쓴다. 파일은 개발에 쓴 테스트 프로젝트에 있다 |
| I6 | 완료(2026-12-10): `joint_dsl.py convert <문서> --import <어휘>... [--keys]`(`Tools/jdsl/patterns.py`, `convert.py`). 어휘의 오브젝트를 표지로 펼쳐 갈래별 패턴(주어졌는지, 참인지, `has`/`last`, 기본값을 문서가 만드는지)을 만들고, 그래프와 맞춰 가장 짧은 호출·형태로 쓴다. `assets` 폴더와 두 번 넘게 쓴 액터·에셋의 `const`도 만든다. 결과를 다시 컴파일해 4.3절로 비교하고, 다른 노드는 1단계로 남긴다. 쇼케이스 32개 모두 원본과 같은 그래프(1단계 2,108줄 → 1,282줄). DM_* 7개는 3판 파일을 에셋에 적용했다(`-AcceptFormat`, 바뀐 것은 블록에 쓴 `DF_Sustain`의 id뿐). `status` 7개 모두 일치, 에셋에서 내보낸 문서를 변환해도 같은 그래프. 서브 그래프가 있는 문서는 1단계로 쓴다(쇼케이스와 DM_*에는 없음) |

| I7 | 완료(2026-12-10): adopt(4.2절). `jdsl/adopt.py`, `convert --adopt`, `Tools/AdoptAsset.ps1`. DM_* 7개 드라이런: 노드를 만들거나 지우는 계획 0건(이름 변경과 노드 포인터 값만, 포인터는 guid로 같은 노드). 테스트 프로젝트의 `JM_JointLab_Sequence`를 실제로 옮김: guid 19개, 위치, 텍스트 키 6개 그대로, 연결 후 적용 0건, `status` 일치(검증 후 되돌림). 이때 변환기의 버그를 고쳤다: 두 형태(`Said`와 프로젝트의 `BarkLine`)에 맞는 줄을 쓰면 컴파일러가 거부하는데, 오류에 노드 이름이 없어 다시 쓰지 못했다. 이제 오류 줄에서 노드를 찾아 1단계로 쓴다(DM_* 4개). 시퀀서 섹션이 있는 쇼케이스 사본(`JM_4_JointMovieTrack`)은 테스트 프로젝트에 쇼케이스 태그가 없어 적용할 수 없어 확인하지 못했다 |

## 7. 지금 컴파일러로 확인한 것 (2026-12-10)

탐색용 파일은 개발에 쓴 테스트 프로젝트에 있다(이 저장소에는 없다).

| 확인 | 결과 |
|---|---|
| 하위 노드 이름(깊이 3), 다른 노드의 하위 노드 참조, 분기 핀 링크(`generic.jdsl`) | 동작 |
| 포인터의 클래스 검사 | 동작. Sustain을 시퀀스 종료 포인터에 넣으면 클래스 오류 |
| 하위 노드가 만든 핀으로 링크(`pins.jdsl`): `"On Break"`, `"Option#1"`, 한 하위 노드의 핀 여러 개 | 동작. 3판 컴파일러는 이 핀을 정보로 알린다(1.5절) |
| 오브젝트 본문의 링크, 다른 오브젝트 호출, 노드 여러 개 | 동작 |
| 오브젝트 본문에서 따옴표 핀 이름의 매개변수(`"Step $i"`) | 2판에서 고쳤고, 3판 컴파일러도 된다 |
| 블록 안의 링크 | 안 됨 → 3판 컴파일러에서 됨 |
| 서브 그래프 | 안 됨 → 3판 컴파일러에서 컴파일과 `decompile` 모두 됨 |
| 탭 들여쓰기 | 오류였음 → 3판 컴파일러는 탭이나 공백을 받고, 한 파일에서 섞으면 그 줄에 오류 하나(A8) |
| 경로 상수 잇기(`$montages/AM_Hello`) | 안 됨 → 3판 컴파일러에서 됨(1.7절) |
| 따옴표 문자열 안의 `$`(`"$montages/…"`) | 그대로 문자다. 3판 컴파일러는 에셋 경로 자리의 경로 아닌 문자열을 경고한다(A12). |
| 문서와 어휘에 같은 이름의 상수 | 동적 범위였음 → 3판 컴파일러는 정의한 파일 기준이고, 바꾸려면 `override const`, 없이 같은 이름이면 오류(A13) |
| 정의되지 않은 오브젝트 | 원인을 알기 어려운 메시지였음 → 3판 컴파일러는 "unknown object or class [Tip]"과 비슷한 이름 제안 |

## 8. 이전 판

이전 판의 설계와 문법 문서는 폐기했다(2026-12-10). 이 문서가 유일한 기준이다.

| 시기 | 판 |
|---|---|
| 2026-06 | 0판 `.joint`(Joint Script Language, 폐기) |
| 2026-10-29 | 1판: `node`, `DF_Text … as id`, `template`, 대본 줄 |
| 2026-10-31 | 2판: 오브젝트 호출, 대사 축약, 문단, JointNative 어휘(지금 컴파일러가 구현한 것) |
| 2026-12-10 | 3판(이 문서) |

이전 판에서 이어 오는 결정: `.jdsl`이 원본이고 컴파일은 한 방향이다. id가 정체성이다. 레이아웃과 에디터 값은 쓰지 않아도 된다. 템플릿의 매개변수는 사용자가 고른다(`extract`).
