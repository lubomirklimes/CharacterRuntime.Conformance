# CharacterScript 1.0

Normative definition of CharacterScript 1.0, the language in which animated characters are scripted on CharacterRuntime. There is one
language definition and one execution policy. The runtime that executes the requests is specified in [Runtime.md](Runtime.md), the
distribution container in [CharacterPack.md](CharacterPack.md), and the conformance suites in [Conformance.md](Conformance.md).
Fixtures cite this document as **CS §n**. The decisions this version rests on, and the claims that still await verification by the
conformance suites, are recorded in §20.

CharacterScript is a structured, statically typed BASIC derived from Visual Basic 6 by restriction, keeping the explicit typing of
Turbo Basic and PowerBASIC, with a small number of extensions for characters, host objects, events and concurrency.

## 1. Conventions

* **must**, **must not**, **should** are normative. Text marked *Rationale*, *Note* or *Example* is not.
* "VB6" means Visual Basic 6.0 as evidenced by the VBA language reference and the VBA language specification (MS-VBAL, version 2.4;
  section numbers below are MS-VBAL's). The VB6 behaviour that verification item V-3 (§20.2) lists was checked against MS-VBAL, and
  the section is cited where the rule is stated; where MS-VBAL is silent, the rule is marked as CharacterScript's own. A "VB6" label is
  informative: the rules stated here are normative either way. *Note:* the comparison of Turbo Basic, PowerBASIC for DOS and VB6 from which the design was derived is a design document; it
  is not part of this specification, and nothing here depends on it.
* **RT §n** refers to [Runtime.md](Runtime.md), **CF §n** to [Conformance.md](Conformance.md), **CP §n** to
  [CharacterPack.md](CharacterPack.md), all in this directory.
* Features are labelled where it matters: **VB6** (same syntax and meaning), **Restriction** (VB6 syntax, part of VB6 removed),
  **Extension** (not in VB6), **Difference** (VB6 syntax with a deliberately different meaning).
* Names are written in their canonical spelling (§16.1); the language is case-insensitive.

## 2. Identity and scope

| Item | Value |
|---|---|
| Language name | CharacterScript |
| File extension | `.charscript` (UTF-8 text) |
| Media type (in packs) | `text/x-charscript` |
| SDK modules | `CharacterRuntime.Script` (NuGet), `@lubomirklimes/character-runtime/script` (npm entry point), `CharacterRuntimeScript` (SwiftPM product) |
| Language version | 1.0, declared by the `Version` line (§3.1) |

CharacterScript describes how characters behave: what they play, say and where they move, in which order or in parallel, and how they
react to the user and to the host application. It is **not** a general-purpose BASIC and makes **no claim of source compatibility**
with Visual Basic 6, Turbo Basic or PowerBASIC. There is exactly **one** language definition and **one** execution policy: no options,
modes or compatibility switches change the meaning of a program, and hosts cannot change it either (they can only lower limits, §17).
There is no Variant, no COM or ActiveX, no `Declare`, and no way to reach native code, files, the network or the operating system.

Relationship to VB6, in one place:

| Category | Contents |
|---|---|
| Compatible (VB6) | statement and block syntax; `Dim`, `Static`, `Const`, `ReDim [Preserve]`, `Erase`; `Byte`, `Integer`, `Long`, `Single`, `Double`, `Boolean`, `String`; numeric promotion and overflow (§6); `Sub`, `Function`, `Call` rule, `ByVal`, `ByRef` (the default), `Optional`, named arguments, `Exit`; `If`, `Select Case`, `For`, `Do`, `While`; fixed, dynamic and multidimensional arrays; operators and precedence; `Set`, `Nothing`, `Is`, `With`; `WithEvents`, handler naming, `Event`, `RaiseEvent`; `On Error GoTo`, `On Error Resume Next`, `Resume`, `Err` object; Banker's rounding; the built-in names of §11 |
| Restrictions | no Variant, Currency, Decimal, Date, LongLong; no classes, collections, `New`, `Property` procedures, `ParamArray`, default properties; no `GoTo` (except error handlers), `GoSub`, line numbers, type suffixes, `DefType`, `Option Base`, `Option Compare`; no fixed-length strings; no I/O, OS, COM or DLL access (§17) |
| Extensions | `Version` line; types `Character`, `Resource` and host interface types; `LoadCharacter`, `HostCharacter`, `HostObject`, `LoadResource`, `LoadResString`; `Unload` of characters; `Parallel`/`Branch`/`Parallel Any`; `Wait For`; `Sleep`; character members (§8); the `Pi` constant (D-16) |
| Differences | `Sub` without `Public` is private; conditions must be Boolean, and Booleans do not mix with numbers; `+` does not convert strings; strings are Unicode scalar sequences and `Asc`/`Chr$` use code points; hexadecimal and octal literals are always `Long` (D-15); formatting is culture-invariant; `Rnd`/`Randomize` use a defined generator; mathematical functions use one specified algorithm (D-14); `DoEvents` is not reentrant; `Set x = Nothing` never disposes; `End` ends the script instance |

## 3. Program structure

### 3.1 A script file

```vb
Version 1.0
Option Explicit                       ' optional; declarations are always required

Const Greeting As String = "Hello"    ' module-level constants
Dim Owl As Character                  ' module-level variables
Dim Visits As Integer
Dim WithEvents Editor As CodeEditor   ' host object whose events the script handles
Event LessonFinished(ByVal Score As Long)   ' events the script raises to the host

Public Sub Main()                     ' an entry point
    Set Owl = LoadCharacter("owl")
    Set Editor = HostObject("editor")
    Visits = Visits + 1
    Owl.Show
    Owl.Speak Greeting & "!"
End Sub

Public Sub Explain(ByVal Topic As String)   ' another entry point, with a parameter
    Owl.Speak "Let us look at " & Topic & "."
End Sub

Private Sub Editor_RunFinished(ByVal Success As Boolean)   ' event handler
    If Success Then Owl.Play "Congratulate" Else Owl.Play "Sad"
End Sub
```

* The first logical line that is not blank or a comment **must** be the **version line** `Version major.minor` (**Extension**;
  `Version` in any letter case, comments may precede it); otherwise the parser reports `missing-version` at that line and parses it,
  and the rest, as module lines (the tree's `version` is then `null`).
* The version is written as a floating literal of the form `digits "." digits` (no sign, no exponent, no missing part: `Version 1.0`,
  `Version 01.00`); *major* and *minor* are the two digit sequences read as decimal integers (leading zeros allowed, compared
  numerically with exact integer arithmetic, whatever their length). Any other form after `Version` (`1`, `1.`, `.5`, `1.0E0`, `"1.0"`,
  nothing) is `unexpected-token`.
* A version 1.0 implementation accepts major 1 with minor 0. A major other than 1 (there is no version 0), or major 1 with a minor
  above 0, is `unsupported-version`, also `Version 0.x`. After `unsupported-version` the parser reports nothing else and returns no tree: a later version
  may use syntax this one does not know. In general an implementation supporting *M.m* accepts major *M* with minor ≤ *m* only.
* Then, in any order: `Option Explicit`, `Const`, `Dim`, `Dim WithEvents`, `Type` declarations (§5.3), `Event` declarations, and
  procedures.
* Executable statements outside procedures are not allowed (as in VB6 modules): code runs only in procedures.
* A file is one module. There is no `Attribute`, no `#If`, no `$INCLUDE`; one script cannot refer to another.

### 3.2 Entry points

An **entry point** is a `Public Sub` (**Difference**: in VB6 an unmarked `Sub` is also Public). Entry points:

* may have parameters of the scalar types (`Byte`, `Integer`, `Long`, `Single`, `Double`, `Boolean`, `String`), `ByVal` or `ByRef`;
  `Optional` parameters with defaults are allowed. A `Public Sub` with an array, record or object parameter is `invalid-entry`. The
  host passes values; a `ByRef` parameter of an entry refers to a copy that the execution owns, so nothing is written back to the
  host;
* are invoked by the host by name (case-insensitive), with arguments by position or by name (§10.1); the host's values are converted
  to the parameter types as for assignment (§6.2), and a conversion failure refuses the start (`argument-type`); a named argument
  that repeats a parameter already given (by position or by name) is `argument-unknown`;
* are also ordinary procedures that the script itself may call.

`Main` is the conventional default entry: a host that is not told which entry to run runs `Main`. A script without `Main` must be
started with an explicit entry name. `Public Function` is not allowed (`invalid-entry`): entries return no value; results go to the host
through `RaiseEvent` or host object members. Event handlers (§9.5) are never entry points and must not be `Public`.

### 3.3 Instance and execution

| Concept | Meaning |
|---|---|
| **Script instance** | a loaded, validated script bound to a script host (§9.3) and the host's bindings. Owns the module variables, `Static` locals, the random generator, script-owned characters and the event queue. Lives until the host disposes it or `End` runs |
| **Execution** | one run of one entry point or one event handler, from its first statement until it returns, fails or is cancelled |
| **Branch** | one `Branch` section of a running `Parallel` block (§9.4); an execution without `Parallel` has one implicit branch |

At most **one execution is active** in an instance. The host may start an entry only while the instance is idle (`instance-busy`
otherwise); event handlers start when the instance becomes idle (§9.5). Module variables keep their values between executions: a host
can call `Lesson1`, later `Lesson2`, and the script remembers what happened (VB6 module lifetime). A script host may hold several
instances (of the same or different scripts); they share the runtime and the clock but nothing else.

## 4. Lexical structure

### 4.1 Characters, lines and comments

* Source text is **UTF-8** (a leading BOM is ignored). Invalid UTF-8 is `invalid-encoding`. Line ends are LF or CR LF; a CR that is
  not followed by LF is `invalid-character`, also inside strings and comments.
* A physical line ending in a space followed by `_` continues on the next line (VB6). At most 24 continuations per logical line (the
  25th is `line-too-long`); a comment cannot be continued.
* `'` starts a comment to the end of the line. `Rem` followed by a space or the line end is a comment statement (it may follow `:`).
* `:` separates statements on one logical line.
* Outside string literals and comments only ASCII characters are allowed; tab and space are whitespace (`invalid-character`).
* A physical line may have at most 1,000 bytes (`line-too-long`): its length is counted in UTF-8 bytes, excluding the line end.
* When the source is given as a string rather than bytes, a leading U+FEFF is ignored (offsets exclude it) and an unpaired surrogate is
  `invalid-encoding`.
* **Source positions.** Lines and columns are **1-based**: the line is the physical line (lines are separated by LF or CR LF; a
  continuation does not change the numbering), the column counts **UTF-16 code units** from the start of that line. Offsets are
  **0-based** UTF-16 code-unit indexes into the decoded text. Positions refer to the text after the leading BOM is removed. A span
  runs from its start position to its end position (exclusive).

### 4.2 Tokens

| Token | Form |
|---|---|
| Identifier | ASCII letter, then ASCII letters, digits or `_`; at most 255 characters (a longer one is `unexpected-token`); compared ignoring ASCII case (below) |
| String-function name | one of the `$`-form names (below), immediately followed by `$` (e.g. `Left$`) |
| Decimal integer literal | decimal digits. Type **Integer** if the value is at most 32,767, else **Long** if at most 2,147,483,647, else **Double** (the nearest Double) — VB6. A value that rounds to infinity is `invalid-number` |
| Hexadecimal / octal literal | `&H` + 1–8 hex digits, `&O` + 1–11 octal digits (letters in either case); type **Long**, value the 32-bit two's complement of the digits (`&HFFFF` = 65,535, `&HFFFFFFFF` = −1). No digit, more than 8 hex or 11 octal digits, or octal digits whose value is 2³² or more (`&O40000000000`) are `invalid-number`. **Difference** (D-15): VB6 types `&H0`…`&HFFFF` as Integer, so `&HFFFF` is −1 there, and needs the `&` suffix, which CharacterScript does not have, for a Long |
| Floating literal | digits with a `.` and/or an exponent: `1.5`, `.5`, `2.`, `1E3`, `1.5E-3`. Type **Double**, the correctly rounded nearest value. A value that rounds to infinity is `invalid-number` |
| String literal | `"` … `"`, where `""` stands for one quote; must close on the same line (`unterminated-string`); any Unicode scalar value except line ends |
| Operators | `+ - * / \ ^ & = <> < > <= >= ( ) , . :=` and `:` |
| Type suffixes | directly after an identifier or number, `%`, `!`, `#`, `@` and `$` are always `type-suffix` errors (`$` is part of the string-function names, below); `&` and `^` are `type-suffix` only when the character after them cannot start an operand, that is, is not an ASCII letter or digit, `.`, `"`, `(`, `-` or `&` (so `2^3` and `a&b` are operators) |

A number directly followed by a letter, digit, `_` or `.` that cannot continue it is `invalid-number`.

There is no literal of type Byte or Single: such values come from conversion (`Dim s As Single: s = 0.1` stores the Single nearest to
the Double 0.1). A sign is never part of a literal: `-32768` is the unary minus applied to the Long 32,768, so it is a Long (VB6).

The **`$`-form names** are exactly `Chr`, `Hex`, `LCase`, `Left`, `LTrim`, `Mid`, `Oct`, `Right`, `RTrim`, `Space`, `Str`, `String`,
`Trim` and `UCase` (case-insensitive). Each may be written with or without `$` with the same meaning (§11), except `String`, which is
the type keyword: the function is written only `String$`. `$` after any other name is `type-suffix`.

**Names and case.** Keywords, identifiers and every name a script declares or uses as an identifier — variables, constants,
procedures, parameters (also in named arguments), labels, record types and fields, events, entry points named by the host — and the
names in host interface descriptions (the interface, its members, events and parameters, which must be identifiers: otherwise
`interface-invalid`, §10.2) are compared **ignoring ASCII case only**: `A`–`Z` equal `a`–`z`, every other character compares by its
code point, and nothing is normalized. Since these names are ASCII, a non-ASCII name from the host (an entry or argument name) matches
none of them. Everything else is data and keeps its own rules: string values compare by scalar values (§6.5); `HostCharacter` and
`HostObject` binding names and `LoadCharacter` and `LoadResource` ids are arbitrary strings, matched exactly (scalar by scalar); animation
and state names are passed to the runtime unchanged and matched as the runtime matches them (§8.3); none of these is restricted to
ASCII or to the identifier form.

There are no line numbers (a number at the start of a line is `unexpected-token`). A **label** is an identifier followed by `:` as the
only content of a line (a comment may follow); it is used only by `On Error GoTo` and `Resume` (§12). A line that starts with
`identifier:` and continues with a statement is `label-not-alone` (write `Call Name` or use two lines).

### 4.3 Reserved words

Keywords cannot be used as identifiers (`reserved-word`); after `.` any keyword may be a member name (`Owl.Wait`, `Owl.Stop`).

```
And Any As Boolean Branch Byte ByRef ByVal Call Case Const Declare Dim Do DoEvents Double Each Else ElseIf End Eqv Erase Error Event
Exit False For Function Global GoSub GoTo If Imp In Integer Is Let Like Local Long Loop Me Mod New Next Not Nothing Object On Option
Optional Or Parallel ParamArray Preserve Private Property Public RaiseEvent ReDim Rem Resume Select Set Shared Single Sleep Static
Step Stop String Sub Then To True Type Unload Until Variant Version Wait Wend While With WithEvents Xor
```

Reserved words without a meaning in version 1 (`Declare`, `Each`, `GoSub`, `Like`, `Local`, `Me`, `New`, `Object`, `ParamArray`,
`Property`, `Shared`, `Stop`, `Variant`, `Global`, `In`) produce a specific diagnostic (`not-supported`, naming the alternative)
instead of a confusing parse error. `Type` is an active keyword (records, §5.3); `Public Type` is `not-supported`. Built-in function,
constant and type names (§11, `Character`, `Resource`, `Pi`) are not keywords but cannot be redeclared (`duplicate-declaration`).

## 5. Declarations, arrays and records

### 5.1 Declarations

| Declaration | Where | Meaning | Label |
|---|---|---|---|
| `Dim x As T` | module or procedure | a variable | VB6 / Restriction (type required) |
| `Dim a(dims) As T` | module or procedure | a **fixed-size** array (§5.2); every bound is a constant expression | VB6 |
| `Dim a() As T` | module or procedure | a **dynamic** array with no elements until `ReDim` | VB6 |
| `Dim WithEvents x As T` | module only | object variable whose events the script observes (§9.5); `T` is `Character` or a host interface type with events (`type-mismatch` otherwise); a `WithEvents` array is `not-supported` | VB6 |
| `Static x As T`, `Static a(dims) As T` | procedure | keeps its value for the life of the instance | VB6 |
| `Const N As T = expr` | module or procedure | a scalar constant; `expr` is a constant expression (literals, constants, operators, `Pi`, and the pure built-ins `Chr$`, `Len`, `Abs`, `CByte`, `CInt`, `CLng`, `CSng`, `CDbl`); evaluated by the binder with the run-time rules, and a run-time error during evaluation is the static error `constant-error` | VB6 / Restriction (type required) |
| `Event Name(params)` | module only | an event the script raises to the host (§9.5); every parameter is declared `ByVal` with a scalar type; a parameter without `ByVal`, `Optional`, an array parameter or a non-scalar type is `not-supported` | VB6 / Restriction |
| `ReDim [Preserve] a(dims) [, …]` | procedure | gives a dynamic array new bounds (§5.2) | VB6 / Restriction (no implicit declaration) |
| `Erase a [, …]` | procedure | §5.2 | VB6 |
| `[Private] Type … End Type` | module only | a record type (§5.3, D-13) | VB6 / Restriction |

`dims` is `bound {"," bound}` with `bound` = `upper` or `lower To upper`; a bound without `lower` has lower bound 0 (there is no
`Option Base`).

* **Every** variable, constant, parameter, field and function has an explicit type: `Dim a, b As Long` is an error for `a`
  (`missing-type`, a static error: the grammar accepts the omitted `As` clause, §15.2).
* **Type names.** In every declaration — variable, parameter, field, function result, `ReDim` — a type name that is not a scalar type, a record type of the script or a built-in object type (`Character`, `Resource`) is a **host interface type**. When the environment lists interface descriptions (possibly none), a host interface type that none of them describes is the static error `unknown-type`; when it lists no descriptions at all, such names are unchecked and their member uses are `unchecked-member` (§10.2). `unknown-interface` (resolve) is only for a host object binding whose interface is not described. Function result types
  follow exactly the rule of variable types.
* Names are unique per scope, and a procedure-level name may not repeat a module-level name (`shadowed-name`, **Restriction**: VB6
  allows it). Every name is unambiguous for the reader, the debugger and an AI author.
* **Default values:** `0` for `Byte`, `Integer`, `Long`, `Single`, `Double`; `""` for `String`; `False`; `Nothing` for object types;
  array elements and record fields likewise, recursively.
* Lifetimes: module variables and `Static` locals — the instance; procedure variables — one call (a fresh, default-initialized set per
  call, also in recursion).
* Scope: module names are visible in all procedures; procedure names only in their procedure. There is no block scope (VB6).

### 5.2 Arrays

| Aspect | Rule |
|---|---|
| Element types | every scalar type, `Character`, `Resource`, host interface types, and record types (§5.3). No arrays of arrays |
| Dimensions | 1 … 8 (`limit-exceeded` statically, error 9 at run time for `ReDim`). Each dimension has a lower and an upper bound, both `Long`, upper ≥ lower (error 9 otherwise; a zero-length dimension is not representable, as in VB6) |
| Fixed-size arrays | `Dim a(10) As Long` (bounds 0 … 10), `Dim m(1 To 3, 1 To 4) As Single`. Bounds are constant expressions; storage exists from the start of the variable's lifetime, default-initialized. `ReDim` of a fixed-size array is the static error `redim-fixed` |
| Dynamic arrays | `Dim a() As T` has **no storage** until `ReDim`. Using its elements, `LBound` or `UBound` before then is error 9 (*Subscript out of range*, VB6) |
| Indexing | `a(i)`, `m(r, c)`: one index per dimension (`index-count` statically for fixed arrays; error 9 at run time for dynamic arrays whose rank differs); each index is converted to `Long` with §6.2 rules (error 6 when out of the Long range) and must lie within its bounds (error 9) |
| Element assignment | `a(i) = v` converts `v` to the element type as for assignment (§6.2); object elements use `Set a(i) = obj` |
| `ReDim a(dims)` | creates new storage with the given bounds (any `Long` expressions, evaluated left to right), default-initialized; the number of dimensions may change. The old elements are released |
| `ReDim Preserve a(dims)` | keeps the elements whose index tuples exist in both the old and the new bounds. The rank and every bound except the **upper bound of the last dimension** must equal the current ones (error 9 otherwise, VB6). New elements are default-initialized; elements beyond a smaller upper bound are discarded. On an array without storage it behaves like `ReDim` |
| `Erase a` | fixed-size array: every element is reset to its default, except that a fixed-size array received as an array parameter is error 10. Dynamic array: the storage is released; the array again has no elements (VB6) |
| Array assignment | `a = b` where `a` is a dynamic array and `b` an array with the same element type: `a` receives a new storage with `b`'s bounds and a **copy** of its elements (object elements copy the reference; records copy by value). Assigning to a fixed-size array is the static error `array-fixed` (VB6); assigning to an array parameter whose argument is a fixed-size array is run-time error 10, as for `ReDim` and `Erase` |
| `LBound(a[, d])`, `UBound(a[, d])` | the bounds of dimension `d` (default 1) as `Long`; `d` outside 1 … rank, or an array without storage, is error 9 |
| Parameters | `Sub Fill(Values() As Long)`: array parameters are **always by reference** (VB6; `ByVal` with `()` is the static error `array-byval`). The argument must be an array variable (or array field) of exactly the element type (`byref-type-mismatch`). The callee may `ReDim`/`Erase` the caller's array when it is dynamic (error 10 when it is fixed-size) |
| Functions | a `Function` cannot return an array (`not-supported`) |
| Identity and aliasing | an array belongs to its variable; there are no array references other than array parameters and `ByRef` element references (§7.4). Two variables never share storage |
| Locking | while a reference to one of its elements is alive (an element passed `ByRef` to a call in progress, §7.4), an array is **locked**: `ReDim`, `ReDim Preserve`, `Erase` and array assignment of it are error 10 (*This array is fixed or temporarily locked*, VB6) and leave it unchanged |
| Allocation | the element count is the product of the dimension lengths, computed without overflow (64-bit or arbitrary precision; a product above the limit is detected before it can wrap). Exceeding the per-array limit or the storage limits of §17.1 is error 7 (*Out of memory*) and leaves the array unchanged |
| Order of checks | `ReDim` and `ReDim Preserve`: (1) the bound expressions are evaluated and converted left to right (their own errors, for example 6); (2) a locked array, or a fixed-size array received as a parameter, is error 10; (3) a rank outside 1 … 8 or an upper bound below its lower bound is error 9; (4) for `Preserve`, a change of the rank or of a bound other than the last upper bound is error 9; (5) an element count above the per-array limit is error 7; (6) the storage limits of §17.1 are error 7. Array assignment: lock (10), then §17.1 (7). `Erase`: lock (10) |
| Failure | a failing `ReDim`, `ReDim Preserve`, `Erase` or array assignment (errors 6, 7, 9, 10) leaves the array exactly as it was |
| `Parallel` | an array is one storage unit for §9.4: element writes, `ReDim`, `Erase` and array assignment all count as writes of the array |

*Note:* index-tuple order and memory layout are not observable; `ReDim Preserve` is defined by index tuples, not by storage order.

### 5.3 Records (D-13)

VB6 user-defined types, restricted:

```vb
Private Type Point
    X As Double
    Y As Double
End Type

Private Type Waypoint
    Place As Point
    Pause As Long
End Type
```

| Aspect | Rule |
|---|---|
| Declaration | module level only, `[Private] Type Name` … `End Type`; a record type is private to the script. `Public Type` is `not-supported` (records do not cross the host boundary). At least one field (`unexpected-token` at `End Type` otherwise); field names are unique within the type (`duplicate-declaration`); a record type name is a module-level name like any other |
| Field types | every scalar type, `Character`, `Resource`, host interface types, other record types (nesting; a type that contains itself directly or indirectly is `recursive-type`), and fixed-size arrays with constant bounds (`Corners(1 To 4) As Point`). Not: dynamic array fields (`Name() As T` is `not-supported`), fixed-length strings, `WithEvents` |
| Default initialization | every field its default, recursively |
| Field access | `p.X`, `path(i).Place.X`, `With p` … `.X = 3` … `End With`; `Set` for object fields; an unknown field is `unknown-member` |
| Assignment and copying | `p = q` (same record type) copies every field **by value**, recursively; object fields copy the reference. Different record types are `type-mismatch`. There is no comparison of records (`=` is `type-mismatch`) |
| Arrays of records | `Dim path(1 To 20) As Point`; `ReDim Preserve` keeps whole records |
| Procedure parameters | records are passed **by reference only** (VB6: a record cannot be passed `ByVal`; `ByVal` is the static error `record-byval`); a record argument that is not assignable (a `Function` result) is passed as a temporary copy (§7.4); a record parameter cannot be `Optional` |
| Function results | a `Function … As Point` returns a copy |
| `ByRef` field access | a field may be passed `ByRef` (`Nudge p.X`); a field of an array element locks the array like an element reference (§5.2) |
| Not allowed | records as entry point parameters (`invalid-entry`), event parameters (`not-supported`, §5.1), `Const` (`type-mismatch`), `RaiseEvent` arguments and host member arguments (`type-mismatch`: they must be scalars); `Wait For` capture variables (`type-mismatch`: they must have exactly the event parameter's scalar type) |
| `Parallel` | a record variable is one storage unit (writes of any field are writes of the variable) |
| Storage | a record occupies the storage cells of its fields, recursively (§17.1) |

*Rationale.* Records reuse the storage-location model that `ByRef` and arrays already need (value copy and field designators), while
positions, paths and lesson data become much clearer than parallel arrays. Conformance group S09 (CF §15) covers them.

## 6. Types and values

### 6.1 Types

| Type | Values | Default | Label |
|---|---|---|---|
| `Byte` | integers 0 … 255 | 0 | VB6 |
| `Integer` | integers −32,768 … 32,767 (16-bit) | 0 | VB6 |
| `Long` | integers −2,147,483,648 … 2,147,483,647 (32-bit) | 0 | VB6 |
| `Single` | IEEE 754 binary32, **finite** values only | 0 | VB6 / Restriction (no NaN, no infinity) |
| `Double` | IEEE 754 binary64, **finite** values only | 0 | VB6 / Restriction (no NaN, no infinity) |
| `Boolean` | `True`, `False` | `False` | VB6 |
| `String` | a sequence of 0 … 65,536 Unicode scalar values (U+0000–U+D7FF, U+E000–U+10FFFF) | `""` | Difference (VB6: UTF-16 code units, about 2 billion) |
| `Character` | a reference to a character agent, or `Nothing` | `Nothing` | Extension |
| `Resource` | a reference to a pack or host resource, or `Nothing` | `Nothing` | Extension |
| host interface types | a reference to a host object of a registered interface (§10.2), or `Nothing` | `Nothing` | Extension |
| arrays | §5.2 | | VB6 / Restriction |
| records | §5.3 | | VB6 / Restriction |

The **numeric types** are ordered by *rank*: `Byte` < `Integer` < `Long` < `Single` < `Double`. A negative zero may arise in Single and
Double arithmetic; it compares equal to 0 and formats as `0`. Using a `Nothing` reference (member access, `Unload`) is error 91
(*Object variable not set*). Deferred types: Variant, Currency, Decimal, Date, LongLong/Quad, extended precision, unsigned types other
than Byte (§19).

### 6.2 Conversions

**Numeric conversion** of a value v to a numeric type T (used by assignment, arguments, indexing, `CByte`/`CInt`/`CLng`/`CSng`/`CDbl`):

| Target | Rule |
|---|---|
| `Byte`, `Integer`, `Long` | from an integer type: exact if in range, else error 6. From Single or Double: round to the nearest integer, ties to even (Banker's rounding, VB6), then the range check (error 6). `CInt(2.5)` = 2, `CInt(3.5)` = 4, `CByte(-0.5)` = 0, `CByte(255.5)` is error 6 |
| `Single` | the binary32 value nearest to v (ties to even). Every Byte and Integer converts exactly; a Long or Double may round. A result whose magnitude rounds beyond the largest finite Single is error 6; a non-zero value that rounds to zero (underflow) is not an error |
| `Double` | from integer types and Single: exact. From Double: unchanged |

**Implicit conversions** (no function needed):

| Where | Rule |
|---|---|
| Assignment `x = e`, `a(i) = e`, field and property writes | numeric → any numeric type by the table above (narrowing included, with error 6 on overflow; VB6 Let-coercion). String, Boolean and object values only to their own type |
| `ByVal` arguments, `Optional` defaults, entry arguments, host member arguments, `Const` values | as assignment |
| `ByRef` arguments that are variables, elements or fields | **no conversion**: the type must be exactly the parameter's type (`byref-type-mismatch`, VB6). Other `ByRef` arguments are temporaries converted as assignment (§7.4) |
| Operands of arithmetic and comparison | **widening** only, to the type chosen by §6.3 (always exact, except Long → Single, which never happens because Long with Single computes in Double) |
| Array indexes, `For` bounds, `Sleep`, member arguments typed `Long` | as assignment to `Long` |
| Operands of `&` | `CStr` (§11.3) |

**Not implicit** (**Difference**: VB6 converts these through Variant or Let-coercion): String ↔ numbers (`type-mismatch`; use `CLng`,
`CDbl`, `Val`, `CStr`, `Str$`), Boolean ↔ numbers (use `CBool`, `CInt(True)` = −1), numbers or Strings → Boolean in conditions.
Object → object only between the same type, or `Nothing`.

*Rationale.* VB6 converts silently between strings, numbers and Booleans; many VB6 bugs come from that. CharacterScript keeps the
conversions every BASIC has always made between numeric types — including narrowing assignment with an overflow error — and makes the
rest explicit with VB6's own conversion functions.

### 6.3 Arithmetic

**Result types.** Let *R* be the higher rank of the two operand types.

| Operator | Result type | Label |
|---|---|---|
| `+`, `-`, `*` | *R*, except: Single with Long → **Double** | VB6 (MS-VBAL 5.6.9.3) |
| `/` | **Single** when one operand is Single and the other is Byte, Integer or Single; otherwise **Double** (two integers divide in Double: `7 / 2` = 3.5) | VB6 (MS-VBAL 5.6.9.3.5) |
| `\`, `Mod` | Byte when both are Byte; Integer when both are Byte or Integer; otherwise **Long** | VB6 (MS-VBAL 5.6.9.3.6) |
| `^` | Double | VB6 (MS-VBAL 5.6.9.3.7) |
| unary `-` | the operand's type, except Byte → **Integer** | VB6 (MS-VBAL 5.6.9.3.1) |

**Evaluation.**

* Integer results (`Byte`, `Integer`, `Long`) are computed exactly and checked against the range of the result type: error 6
  (*Overflow*) when outside, also for intermediate results (`Dim i As Integer: i = 200 * 200` fails because Integer × Integer is
  Integer, as in VB6). A constant expression the binder folds — a `Const` value or an array bound in a declaration — that overflows
  is the static error `constant-error`; any other foldable expression that fails is evaluated, and fails, at run time.
* Single results are the correctly rounded binary32 value of the exact result (IEEE 754 round to nearest, ties to even). Computing in
  binary64 and rounding once to binary32 gives exactly this for `+ - * /` and `Sqr`, so TypeScript uses `Math.fround(a op b)`, .NET
  `float` and Swift `Float`.
* Double results are IEEE 754 binary64, round to nearest, ties to even. Implementations must not use fused multiply-add or extended
  precision for any operation of this section.
* A Single or Double result that is infinite is error 6; a result that underflows to zero or a subnormal is not an error.
* `/`: a zero divisor is error 11 (*Division by zero*) when the dividend is non-zero, error 6 when the dividend is also zero (VB6, MS-VBAL 5.6.9.3.5).
* `\` and `Mod`: each operand is first converted to the result type by §6.2 (Banker's rounding, error 6 when out of range: `7.5 \ 2` =
  4, `19 Mod 6.7` = 5); then integer division truncating toward zero, and the remainder with the **sign of the dividend**
  (`-7 Mod 3` = −1, `7 Mod -3` = 1); error 11 for a zero divisor; `-2147483648 \ -1` is error 6.
* Byte arithmetic is unsigned: `CByte(1) - CByte(2)` is error 6.
* **Signed zero.** Single and Double keep the sign of zero as IEEE 754 defines it: unary `-` of a Single or Double 0 is −0;
  `Int`, `Fix` and `Round` keep the sign of x (`Fix(-0.5)` = −0, §11.4); `Sqr(-0)` = −0; `CDbl` and `Val` keep a written `-`
  (`Val("-0")` = −0, §11.2); exponentiation follows §6.4. −0 compares equal to 0 (§6.5). It is formatted as `"0"` by `CStr` and as
  `" 0"` by `Str$` (§11.2, §11.3). Integer types have no −0.

### 6.4 Exponentiation

`a ^ b` converts both operands to Double and computes `Pow(a, b)` with the algorithm of §11.4 (decision D-14):

| Case | Result |
|---|---|
| b = 0 | 1 (also for a = 0) |
| a = 0, b > 0 | 0, or −0 when a is −0 and b is an odd integer |
| a = 0, b < 0 | error 5 (*Invalid procedure call*; VB6, MS-VBAL 5.6.9.3.7) |
| a < 0 and b not integral | error 5 (not defined in the reals; VB6) |
| a < 0 and b integral | the sign follows the parity of b |
| result infinite | error 6 |
| result underflows | 0 or a subnormal, no error |

The cases b = 0, a = 0 and a < 0 with a non-integral b are decided before the algorithm runs; otherwise the result is the value of
the specified algorithm (§11.4, `__ieee754_pow`) for the converted operands, and an infinite value is error 6. *Note:* the specified algorithm is expected to return integral powers whose exact result is representable exactly (`2 ^ 10` =
1024, `10 ^ 15` = 1E+15); this claim is verification item V-6 (§20, verified) and is not assumed by any other rule.

### 6.5 Comparison, logic and bitwise operators

* `=`, `<>`, `<`, `>`, `<=`, `>=` compare two numeric values **exactly**: both are widened to Double (always exact) and compared
  numerically (−0 = 0). `CSng(0.1) = 0.1` is `False` because the Single nearest 0.1 differs from the Double nearest 0.1 (VB6).
* Strings compare by Unicode scalar values, element by element; a proper prefix is smaller (binary comparison; there is no `Option
  Compare Text`). Booleans compare with `=` and `<>` only. Any other combination is `type-mismatch`. The result is Boolean.
* `Is` compares two object references (the same object, or both `Nothing`). `=` on objects or records is `type-mismatch`.
* `Not`, `And`, `Or`, `Xor`, `Eqv`, `Imp`:
  * on two Booleans: logical;
  * on integer types: **bitwise** on the two's complement representation, in the result type Byte (both Byte), Integer (both Byte or
    Integer) or Long (otherwise); `Not` of a Byte is 255 − b, of an Integer or Long −1 − x (`Not 10` = −11, VB6);
  * Single and Double operands are converted to Long first (§6.2, error 6 when out of range) and the result is Long (VB6, MS-VBAL 5.6.9.8);
  * a Boolean with a number is `type-mismatch` (**Difference**: VB6 treats True as −1).
* There is **no short-circuit evaluation**: both operands are evaluated, left before right (VB6).
* Conditions (`If`, `ElseIf`, `Do While/Until`, `Loop While/Until`, `While`, single-line `If`) must be Boolean (**Difference**).

### 6.6 Concatenation

`&` converts numeric and Boolean operands with `CStr` (§11.3) and joins. `+` joins two Strings (VB6); a String and a number with `+` is
`type-mismatch` (**Difference**). A result longer than 65,536 scalar values is error 14 (*Out of string space*).

### 6.7 Precedence

From highest to lowest (VB6; all binary operators are left-associative):

| Level | Operators |
|---|---|
| 1 | `^` (its right operand may carry unary `-`: `2 ^ -1`) |
| 2 | unary `-` (so `-2 ^ 2` = −4) |
| 3 | `*`, `/` |
| 4 | `\` |
| 5 | `Mod` |
| 6 | `+`, `-` |
| 7 | `&` |
| 8 | `=`, `<>`, `<`, `>`, `<=`, `>=`, `Is` |
| 9 | `Not` |
| 10 | `And` |
| 11 | `Or` |
| 12 | `Xor` |
| 13 | `Eqv` |
| 14 | `Imp` |

### 6.8 Evaluation order

Operands, arguments and array indexes are evaluated **left to right**, each completely before the next. An assignment evaluates the
target's index expressions (left to right), then the right-hand side, then checks the indexes against the bounds, then writes: an
out-of-range index raises error 9 after the right-hand side has been evaluated (its `Rnd` draws and host calls have happened), and
nothing is written. A `For` statement evaluates start, limit and step once, in that order. This fixes the
order of `Rnd` draws, of host member calls and of errors inside expressions.

### 6.9 Numerical determinism

Every value a script computes is one of three kinds, and the language treats them differently:

| Class | Operations | Requirement |
|---|---|---|
| **1. Exact** | integer arithmetic; Single and Double `+ - * /`; `Sqr`; comparisons; every conversion and rounding (§6.2, `Int`, `Fix`, `Round`); parsing (`Val`, `CDbl` of a string); formatting (§11.3); `Rnd`; string functions | **bit-identical** results on every platform; defined by this document alone |
| **2. Specified algorithm** | `Sin`, `Cos`, `Tan`, `Atn`, `Log`, `Exp`, non-trivial `^` | **bit-identical** as well, because they are defined by one shared algorithm (§11.4, D-14), not by each platform's library |
| **3. Consumers** | control flow (conditions, `Select Case`, loop counts), request arguments (`MoveTo` coordinates, `Wait` durations), strings shown or spoken | receive only values of classes 1 and 2, so they are identical everywhere |

There is **no numerical tolerance anywhere in the language**: a tolerance would not stop two platforms from taking different
branches (`If Sin(a) > 0.5`) or moving a character to different pixels, and such a difference could then change request order and
timing. Tolerances exist only in presentation outside the language (rendering, audio decoding), as in the runtime (RT §20).

*Note on platform libraries.* .NET (`Math.Sin`, the C runtime of each OS), Apple `libm`, glibc and the JavaScript engines (V8 and
SpiderMonkey use fdlibm ports, JavaScriptCore the system library) are each accurate to about one unit in the last place, but they are
**not** bit-identical with each other, and ECMAScript explicitly leaves the results implementation-approximated. A tolerance of one ulp
would therefore be honest about accuracy but would still let control flow diverge; that is why D-14 specifies a shared algorithm.

## 7. Statements and procedures

### 7.1 Assignment

| Statement | Meaning | Label |
|---|---|---|
| `[Let] x = expr`, `a(i, j) = expr`, `p.X = expr` | assigns a scalar or record value with §6.2 conversions | VB6 |
| `obj.Property = expr`, `.Property = expr` | assigns a writable member (§8.3, §10.2) | VB6 |
| `Set x = objectExpr` | assigns an object reference; `Set` is required for object types and forbidden for other types (`set-required`, `set-not-allowed`) | VB6 |
| `a = b` (arrays) | §5.2 | VB6 |
| `ReDim [Preserve]`, `Erase` | §5.2 | VB6 |

### 7.2 Control flow

| Statement | Rules | Label |
|---|---|---|
| `If c Then stmts [Else stmts]` (one line) | `stmts` are simple statements separated by `:` | VB6 |
| `If c Then` … `ElseIf c Then` … `Else` … `End If` | | VB6 |
| `Select Case e` … `Case list` … `Case Else` … `End Select` | list items: `v`, `a To b` (matches when `a <= e` and `e <= b`), `Is op v` with `op` one of `=`, `<>`, `<`, `>`, `<=`, `>=` (`Case Is Is …` and any other operator are `unexpected-token`), separated by commas; the first matching `Case` only; `e` evaluated once, items in order and each item's expressions left to right, until one matches; types as for `=` (§6.5) | VB6 |
| `For v = a To b [Step s]` … `Next [v]` | `v` is a local variable of a numeric type; `a`, `b`, `s` are converted to `v`'s type and evaluated once; `s` ≠ 0 (error 5 otherwise); the body runs while `v <= b` (`s` > 0) or `v >= b` (`s` < 0); the increment `v = v + s` follows §6.3 (an Integer loop that would step past 32,767 is error 6, as in VB6); afterwards `v` holds the first value that failed the test. Assigning `v` in the body, or passing it `ByRef` to a procedure that may write that parameter, is `loop-variable-assigned` (**Restriction**) | VB6 |
| `Do [While c \| Until c]` … `Loop`, or `Do` … `Loop [While c \| Until c]` | a condition at one end at most | VB6 |
| `While c` … `Wend` | | VB6 |
| `Exit Do`, `Exit For` | leaves the innermost loop of that kind; elsewhere `invalid-exit` | VB6 |
| `Exit Sub`, `Exit Function` | returns from the procedure | VB6 |
| `With expr` … `End With` | `expr` is an object or an **assignable** record (a variable, element or field; `With F()` or `With (p)` on a record is `type-mismatch`); `.member` refers to the object or record, evaluated once; for a record or array element the `With` holds a reference to it (locking an array as in §5.2); nesting allowed, the inner `With` applies | VB6 |
| `End` | ends the script instance (§9.7) | VB6 / Difference |

There is no `GoTo` except `On Error GoTo`, no `GoSub`, no `On … GoTo/GoSub`, no `Stop` and no `For Each` in version 1.

### 7.3 Procedures and calls

```vb
[Public | Private] Sub Name[(params)]
    …
End Sub

[Private] Function Name[(params)] As Type
    …
    Name = result            ' the return value (VB6)
End Function

params := param {"," param}
param  := [Optional] [ByVal | ByRef] name[()] As Type [= constantExpression]
```

* `Optional` parameters must have a default (a constant expression) and follow the required ones. There is no `IsMissing`. An omitted
  `ByRef` argument passes a temporary holding the default. Array and record parameters cannot be `Optional`. An `Optional`
  object parameter (`Character`, `Resource`, a host interface type) may have the default `Nothing`; an omitted argument is then `Nothing`.
* Calls (**VB6** rule):
  * statement form: `Name arg1, arg2` or `Call Name(arg1, arg2)`; with no arguments `Name` or `Call Name`;
  * `Name(arg1, arg2)` as a statement is a parse error (`call-parentheses`) whose message shows both forms; `Name (arg)` is accepted:
    the parentheses make one **parenthesized expression** (§7.4) and the formatter keeps them;
  * in expressions: `Name(args)` (a function with no parameters may be written `Name` or `Name()`);
  * a function may be called as a statement; its value is discarded (VB6);
  * named arguments: `Owl.Play "Wave", Interrupt:=True` — positional arguments first, each parameter at most once
    (`duplicate-argument`, `unknown-argument`, `missing-argument`, `too-many-arguments`). Named arguments are valid for script
    procedures, character members and host members. **Built-in functions and `Randomize` take positional arguments only** (§11): a
    named argument to them is `unknown-argument`.
* Member calls follow the same rule: `Owl.Play "Wave"`, `Call Owl.Play("Wave")`, `n = Editor.LineCount()`.
* Recursion is allowed; each call has its own frame and locals; the call depth is limited (§17; error 28 *Out of stack space*).
* Procedures may be called before their definition. There is no overloading.
* The return value of a `Function` starts as its type's default value.

### 7.4 Parameter passing: `ByVal` and `ByRef`

| Aspect | Rule | Label |
|---|---|---|
| Default | a parameter without `ByVal` or `ByRef` is **`ByRef`** | VB6 |
| `ByVal` | the parameter is a **writable local copy**, initialized from the argument converted as for assignment; writes never reach the caller | VB6 |
| `ByRef` | the parameter **is** the argument's storage location: reads and writes go to the caller's variable, array element or record field | VB6 |
| Assignable arguments | a variable, an array element `a(i)`, a record field `p.X`, or a parameter (which passes on its own location). Only these are passed by reference | VB6 |
| Type compatibility | an assignable argument for a `ByRef` parameter must have **exactly** the parameter's type (`byref-type-mismatch`: an `Integer` variable cannot be passed to a `ByRef … As Long` parameter, as in VB6). Object parameters require the same object type | VB6 |
| Other arguments | constants, literals, expressions, function results, **parenthesized arguments** (`Twice (n)`, `Call Twice((n))`), properties of characters and host objects, `Const` names, and `With` members of objects: the callee receives a **temporary** holding the value converted to the parameter's type; writes go to the temporary and are discarded. A parenthesized argument therefore forces passing by value (VB6) | VB6 |
| Aliasing | the same location may be passed to two `ByRef` parameters, or be both a `ByRef` parameter and a module variable the callee uses; reads and writes then see each other at once (VB6 semantics, no copy-in/copy-out) | VB6 |
| Array elements | `Bump a(i)` passes the element's location; the index is evaluated once at the call; the array is locked (§5.2) until the call returns | VB6 |
| Object references | `ByRef` passes the **variable** holding the reference: `Set p = Nothing` in the callee clears the caller's variable. `ByVal` passes a copy of the reference (the object itself is shared either way) | VB6 |
| Arrays and records | always by reference (§5.2, §5.3) | VB6 |
| Representation | references are **interpreter-managed storage locations** (a frame slot, an array element of a given storage, a record field path), never native addresses; there is no pointer arithmetic, no `VarPtr`, and a reference cannot be stored in a variable, returned or captured | Restriction |
| Lifetime across blocking points | a reference is valid while the call that received it is active. The caller's frame, the array storage (locked) and module storage cannot disappear during that time, so a reference survives every blocking point inside the call (`Sleep`, requests, `Wait For`, host calls) | |
| Recursion | every activation has its own frame; a reference may point into any outer frame, which stays alive until the inner call returns | |
| Cancellation and errors | when a call ends by an error or by cancellation, writes already made through references remain (VB6 has no rollback) | VB6 |
| Static analysis | for every procedure the binder computes which `ByRef` parameters it **may write**, directly or through calls (a fixed point over the static call graph; there are no indirect calls). This feeds `loop-variable-assigned` (§7.2) and the `Parallel` write sets (§9.4) | Extension (tooling) |
| Host boundary | host members and events take values only (`ByVal`); a `ByRef` declaration in an interface description is refused at registration | Restriction |

```vb
Private Sub Swap(A As Integer, B As Integer)      ' ByRef by default
    Dim T As Integer
    T = A: A = B: B = T
End Sub

Swap X, Y          ' exchanges X and Y
Swap (X), Y        ' (X) is a temporary: only Y changes
```

## 8. Character objects

### 8.1 Obtaining characters

| Expression | Result | Ownership | Label |
|---|---|---|---|
| `LoadCharacter("id")` | loads character `id` through the host's resolver (for a script from a pack, the pack's own characters, CP §6.3, §12.2) into the session's `AgentHost` | **script-owned**: belongs to the instance | Extension |
| `HostCharacter("name")` | the agent the host bound under `name` | **host-bound**: belongs to the host | Extension |

* The argument must be a **constant** String expression (`dynamic-name` otherwise), so that tools know every character a script needs
  without running it (pack validation, preloading).
* `LoadCharacter` with the same id returns the **same** object while it is loaded (one agent per id per instance). After `Unload`, a
  new `LoadCharacter` creates a new agent. The limit on characters loaded by an instance (§17, error 1050) counts the characters
  loaded at that moment: an unloaded character no longer counts.
* A character that cannot be resolved is error 1031 (*Character unavailable*) at the call; a host binding that does not exist is the
  same error.
* There is no file-name or URL form. Loading an ACS file is the business of the host's resolver (an editor maps ids to files; a pack maps
  them to entries).
* A script-owned character starts hidden at position (0, 0) with the runtime's defaults (RT §10, §13); a script places it with
  `Left`/`Top` or `MoveTo` and shows it with `Show`.

### 8.2 Lifetime and identity

| Operation | Script-owned | Host-bound |
|---|---|---|
| `Set x = Nothing` | clears the variable only | clears the variable only |
| `Unload x` | cancels the character's requests submitted by the instance, unloads the agent (RT §17.2 `Unload`), and sets every variable, array element and field of the instance that refers to it to `Nothing`. It ends a `WithEvents` subscription to the character (§9.5) but does not remove that variable's events already queued | error 5 (*Invalid procedure call*: a host character cannot be unloaded) |
| End of the instance | unloaded | untouched (the instance's own requests are cancelled) |
| `a Is b` | same agent | same agent |
| Passing to procedures, arrays and fields of characters | allowed (references) | allowed |

A script may use a host-bound character while the host also submits requests to it. The runtime queue orders them (RT §4.1); the script
cancels only requests it submitted itself, except through `Stop`, `StopAll` and `Interrupt:=True`, which act on the whole agent as the
runtime defines.

### 8.3 Members

All members map to runtime operations (RT §4–§16); `Wait` uses the timed wait of runtime extension **R1** (§8.4, RT §4.6).

**Request methods.** Each submits one runtime request and **suspends the execution (or branch) until the request reaches its
completion condition** (§9.2). The suspension never blocks the host's UI thread: it is a state of the interpreter, resumed by the
script host's `advance` (§9.3). A request that ends `Failed` raises the error of §12.3; one cancelled by anyone other than its own
execution raises error 1020. This includes a request cancelled by someone else before it starts (a `PlayState` among them).

| Member | Parameters | Runtime operation | Completes when |
|---|---|---|---|
| `Show` | `[Fast As Boolean = False]` | Show (RT §10) | request terminal |
| `Hide` | `[Fast As Boolean = False]` | Hide | request terminal |
| `Play` | `Animation As String`, `[Interrupt As Boolean = False]` | Play | request terminal. A looping animation never ends by itself: end it from a `Parallel Any` or with `Stop` from another branch (§9.4) |
| `PlayState` | `State As String`, `[Interrupt As Boolean = False]` | PlayState (RT §11) | the request **starts**, or ends `Completed` or `Failed` without starting (cancelled by someone else before it starts: error 1020, as above). State requests are interruptible (RT §4.3): the character's next request preempts it (§9.1 case 6, D-17) |
| `Speak` | `Text As String`, `[Audio As Resource]`, `[Balloon As Boolean]`, `[Interrupt As Boolean = False]` | Speak (RT §14, §16); `Audio` is recorded speech from a resource (§10.3); `Balloon` omitted means the session setting | request terminal: when the character has left its speaking animation (RT §4.1), which may be after the speech's duration (for example one frame later for a release exit) |
| `Think` | `Text As String`, `[Interrupt As Boolean = False]` | Think | request terminal |
| `MoveTo` | `X As Double`, `Y As Double`, `[Speed As Double]` (omitted: the agent option) | MoveTo (RT §13.2) | request terminal |
| `GestureAt` | `X As Double`, `Y As Double` | GestureAt (RT §13.3) | request terminal |
| `Wait` | `Milliseconds As Long` (0 … 600,000; error 5 otherwise) | timed wait (R1, RT §4.6) | request terminal |

`Text` longer than 4,096 UTF-16 code units (the runtime's limit, RT §19) is error 5 before anything is submitted. Animation and state
names are matched as the runtime matches them (ignoring case). Coordinates are passed to the runtime as the exact Double values the
script computed.

**Control methods.** They submit no request and do not block.

| Member | Runtime operation |
|---|---|
| `Stop` | `StopAll()` with the default mask (all kinds except Show and Hide, RT §4.2) |
| `StopAll` | `StopAll(All)` |
| `DismissBalloon` | DismissBalloon |

`Stop` and `StopAll` act on the whole agent. When they end a request that a branch of the **same execution** is waiting for, that
branch continues **without error** (the script asked for it); requests of other executions or of the host raise error 1020 there.
Within `Parallel` they are *control operations* and need no lease (§9.4).

**Properties.**

| Property | Type | Access | Runtime |
|---|---|---|---|
| `Name` | String | read | the id passed to `LoadCharacter`, or the host binding name |
| `Left`, `Top` | Double | read / write | `Position` (top-left, RT §13.1); writing calls `SetPosition` with the other coordinate unchanged |
| `Width`, `Height` | Double | read | character frame size × `Scale` |
| `Scale` | Double | read / write (> 0, else error 5) | `Scale` |
| `Visible` | Boolean | read | the visibility is `Showing` or `Visible` |
| `IdleEnabled` | Boolean | read / write | idle enabled (RT §12) |
| `SoundEffectsEnabled` | Boolean | read / write | sound effects |
| `SpeechEnabled` | Boolean | read / write | speech enabled (RT §16.2); reads the effective value (the Style TTS bit while unset) |
| `BalloonEnabled` | Boolean | read / write | balloon enabled for the session |

*Methods or properties?* What takes time or queues is a method; state that can be read at any instant is a property; a write is a
property only when it is immediate in the runtime. Visibility is read-only because changing it takes time (`Show`/`Hide`). The setters
are runtime session settings (RT §20 portable contract); their availability in every SDK is verification item V-4 (§20).

**Events** (with `Dim WithEvents x As Character`, §9.5):

| Event | Raised when |
|---|---|
| `Click()` | the host reports a click or tap on the character |
| `DoubleClick()` | the host reports a double click or double tap |

Character events come from the **host's player**, not from the runtime, which has no input events (RT §18). A host without pointer
input never raises them. The runtime's own events (frames, balloons, request records) are not visible to scripts.

### 8.4 Runtime extensions

Three extensions of the runtime, approved for CharacterScript and specified normatively in Runtime.md:

| Id | Extension | Why | Runtime rule |
|---|---|---|---|
| **R1** | timed wait: a `Wait` request with a duration, which occupies the agent's queue for a whole number of milliseconds and then completes; cancellable like every request; a zero duration completes at once | `Character.Wait` keeps the character busy (no idle) and ordered with its other requests | RT §4.6 |
| **R2** | `AgentHost.NextDueTime()`: the earliest logical time at which an agent of the host has unprocessed work — never before the processed time, and equal to it for work that became due without time passing — or *none* | the script host steps the clock exactly to the times at which awaited requests can end (§9.3) | RT §4.7 |
| **R3** | recorded speech from **encoded audio with a declared duration**: the runtime times the speech by the declared duration and hands the encoded audio to the platform's audio output | MP3 speech from packs (§10.3, CP §8.1) | RT §16.5 |

Their fixtures are new groups of the runtime suite (CF §10, C15–C17); the original runtime fixtures and their digest are kept as the
`runtime-1.0` baseline (CF §2.1). R2 is **required** for script execution: an SDK without R2 cannot run scripts. 1 ms clock stepping
is not a production mechanism; it may only serve as a test oracle in conformance runners (CF §13.6).

## 9. Execution model

### 9.1 Blocking interpreter and the equivalence requirement V-1

CharacterScript uses a **blocking statement-by-statement interpreter on exact logical time**: statements execute one at a time in
program order; a request method suspends its execution or branch until the request reaches its completion condition; the script host
advances the runtime clock exactly to the times at which something a script waits for can happen (§9.3). Concurrency exists only where
the program says so (`Parallel`, §9.4). Requests are never submitted ahead of the statement that submits them: a speculative
pre-submission model could not keep fail-fast errors, property reads, host calls and `Rnd` draws in program order.

The runtime starts a queued request at the logical end time of the request before it (RT §4.2 *Start times*) and a request submitted to
an empty queue at its submission time. Submitting each request at the previous one's end time is therefore *expected* to produce the
same events as queuing them together. **This is not assumed:** verification item V-1 (§20.2: verified for .NET) requires the conformance
suite to demonstrate it for every case marked *expected equivalent* below (CF §15, group S10); the table records the analysis of
RT §4–§14 that the fixtures must confirm. The column *Specified script behavior* is normative whatever the verification finds.

| # | Case | Queued together | Submitted one by one at each end time e | Specified script behavior |
|---|---|---|---|---|
| 1 | Start time of the next request | starts at e (RT §4.2) | submitted at e to an empty queue, starts at e | equivalent |
| 2 | `request-queued` record | at the submission time (before e) | at e | **differs by construction**: the script submits at e. V-1 compares every record except the queued record's time |
| 3 | Exit paths after a stop or interrupt | the exit cursor plays inside the next animation request (RT §6) | the cursor stays pending while the queue is empty ("the stopped frame stays until such a request arrives") and plays inside the next one | expected equivalent; fixtures with exit branches, `-2` branching and silent interrupt exits |
| 4 | Named returns (return type 0) | stored at natural completion, played inside the next animation request | same: stored, pending over the empty queue, played in the next | expected equivalent; fixtures with a named return, a missing return (`return-skipped`) and a request without animation in between |
| 5 | Idle transitions | the agent is never idle between back-to-back requests | idle needs 4,000 ms after the last end (RT §12); none can start at e; every submission resets the idle level in both cases | expected equivalent; fixtures with a request submitted exactly when an idle request would become due (the script's `Sleep 4000` then a request) |
| 6 | **State requests** (`PlayState`, interruptible, RT §4.3) | a state request that would start while a later request is queued is **skipped** (`Interrupted`) | the state request **starts** at e (nothing is queued yet); the script resumes at its start (§8.3); the character's next request, submitted at the same time, **preempts** it through its exit path | **unavoidable difference** (D-17). Specified behavior: a state request always starts, and is preempted by the next request of that character. The validator warns (`state-preempted`) when a `PlayState` is followed, in the same block, by a request method on the same character, as found by the scan of §16.3 (*Binder resolutions*, `state-preempted`), which is normative. That the runtime produces exactly this sequence (start at e, then preemption through the exit path at e) is verification item V-10 (§20.2, verified) |
| 7 | Failed requests | a submission failure (`unknown-animation`, …) is recorded at the submission time; later queued requests still run | the failure is recorded at e; the error is raised in the script (fail-fast) and later statements do not run unless handled | defined by the script model; V-1 does not apply to submission failures. Failures at start (`resource`, a state chosen at start) happen at e in both and are compared |
| 8 | Simultaneous completion and submission | the next request starts in the same scheduler step | `AgentHost.Advance()` at e returns, then the script submits at e | per agent equivalent; across agents the **order** of same-time events differs (other agents' events at e precede the new request's records). Specified: §9.3 defines the trace order; V-1 compares event sequences per agent |
| 9 | Zero-duration requests (`Show` when visible, `Hide` when hidden, `Wait 0`, an animation of zero-duration frames) | complete at their start time | complete inside the submission call (RT §4.2: work due at submission completes before the call returns); the statement does not block | expected equivalent; same-time loops are bounded (§9.3) |
| 10 | Sound effects and held animations | completion waits for clip durations and release exits (RT §9, §4.1) | same: completion is a property of the request, not of the queue | expected equivalent |
| 11 | Host requests on a host-bound character | queued between script requests in FIFO order | a host request submitted while the script request runs starts first | defined: FIFO across submitters (RT §4.1); not a V-1 case |

A difference found by the fixtures for a case marked *expected equivalent* is not resolved by a second submission policy: the case
becomes a specified difference in this table, with its own fixture.

### 9.2 Blocking points

An execution or branch runs statements until it reaches a **blocking point**, then waits; everything between two blocking points
happens at one logical time.

| Statement | Resumes |
|---|---|
| a request method (§8.3) | when the request is terminal (`PlayState`: when it starts or ends); a request completed inside its submission does not block |
| `Sleep ms` (`Long`, 0 … 600,000; error 5 otherwise) | at logical time now + ms; `Sleep 0` resumes in the same `advance`, after the other runnable branches (a yield) |
| `Wait For obj.Event` | when a matching event is taken from the queue (§9.5) |
| a host member call (§10.2) | when the host completes it (at once if the host completes inside the call) |
| `End Parallel` | when the branches are done (§9.4) |
| `DoEvents` | when the handlers it runs have finished (§9.5) |

`Sleep` is the script's own pause (**Extension**; the unit follows the Windows `Sleep` function that VB6 programs declared; Turbo
Basic and PowerBASIC for DOS use `DELAY` in seconds). `Sleep` involves no character, so a sleeping script's characters may go idle
(RT §12); `Owl.Wait 1000` keeps Owl busy for that time.

*Four kinds of waiting:* **script wait** `Sleep`; **queue wait** `Owl.Wait`; **request wait**, implicit in every request method;
**event wait** `Wait For`.

### 9.3 Clock advancement (normative)

A **script host** owns the `AgentHost`'s manual clock. Applications advance the script host instead of the `AgentHost`. Its state is the
processed time **T** (initially the clock's time), the instances, and a queue of **pending host input** (character clicks, host object
events, host call completions), each stamped with T when the host delivers it.

```
advance(target):                                   target ≥ T, else misuse (throws), as the runtime refuses an earlier time
    if an instance is suspended by the debugger: return no events, T unchanged and reachedTarget false   (see Paused)
    settle()                                        each settle below may stop the advance when the per-advance budget runs out (Partial advance)
    while T < target and no instance is suspended by the debugger:      (a settle may suspend one; see Paused)
        candidates = { target }
                   ∪ { every Sleep deadline > T }
                   ∪ { agentHost.NextDueTime() }   only while some execution or branch waits for a request (R2); ≥ T
        t = min(candidates)                         t = T advances the runtime again without moving the clock
        clock.Set(t); T = t
        events += agentHost.Advance()              all runtime work due ≤ t, in the runtime's own order
        collect the requests that became terminal, ordered by end time, then by submission sequence, and mark the awaited ones,
        and every Sleep with deadline ≤ t, as satisfied
        settle()
    return events and script events, in the order they were produced, T and reachedTarget (true when T = target and no instance is suspended by the debugger)

settle():                                          at the fixed time T
    repeat
        move pending host input into the instances (event queues, host call completions)
        for each instance in creation order:
            start an event handler if the instance is idle (§9.5)
            run every runnable execution and branch, in the order of §9.4, until each reaches an unsatisfied blocking point
        events += agentHost.Advance()              at T, without moving the clock: processes only work due at T and delivers
                                                   the runtime events the round's statements recorded
    until nothing progresses (nothing is runnable and no host input is pending)
```

T moves only inside `advance`; every `advance` settles at T first, even when target = T.

| Situation | Rule |
|---|---|
| Work already due at T | the runtime processes it inside `Advance` or inside the submitting call (RT §4.2). Work that became due at T without time passing (events a call recorded, a finished synthesis, the end of another agent's request observed by a cross-agent wait, RT §4.7) makes `NextDueTime()` equal T; the loop then calls `agentHost.Advance()` at T without moving the clock. Immediately after an `Advance` at T, with no call in between, `NextDueTime()` is greater than T or none, so the loop progresses; calls made by `settle` at T can make work due at T again, bounded by the work-unit limits below |
| Several operations due at the same time | the runtime processes its own work in its own order (RT §17.2: agents in the order they were added); then `settle` resumes satisfied waiters: instances in creation order, executions before their branches, branches in source order (§9.4) |
| Zero-duration requests | complete inside the submission; the statement continues without a blocking point |
| Requests created during `settle` | submitted at T; they start at T when the agent's queue is empty (RT §4.2); their later work is found by the next `NextDueTime()` |
| Sleep deadlines | are candidates for t; a `Sleep` resumes in the `settle` at its deadline, after the runtime's events of that time |
| Host event delivery | the host may deliver input at any time (between `advance` calls or from a callback during one); it is stamped T, appended to the pending queue in delivery order, and moved into the instance at the next `settle` round. It is never processed reentrantly inside a running statement |
| Host call completion | the same as host input: the waiting statement resumes in the next `settle` round at T. A host that completes inside the call resumes the statement immediately |
| Idle | idle requests are runtime work like any other; the script host does not treat them specially. When no execution waits for a request, the script host jumps directly to the next Sleep deadline or the target and lets the runtime process everything in between with its own exact pump |
| Cancellation | the host's `cancel()` takes effect at once at time T: the execution's requests are cancelled through the runtime at T (§9.6); nothing waits for the next `advance` |
| Paused execution (debugger) | when a breakpoint or a completed step suspends an instance during `settle`, that `settle` finishes (the other instances run as usual; the suspended one runs nothing more) and `advance` returns at once with T unchanged and `reachedTarget` false, also when T equals the target. While an instance is suspended, `advance` returns no events and T does not move, so no agent of the script host advances (the preview freezes). Resuming continues from T; the time spent suspended does not exist logically. Nothing of the suspended instance runs while it is suspended, also not the remaining branches of a `Parallel` that was starting its branches (§16.6 *Suspension points*). Agent `Pause` (RT §2) is different: a paused agent's requests do not progress, `NextDueTime` ignores it, and a script waiting for its request waits until it resumes |
| Repeated updates at the same time | `advance(T)` with target = T runs `settle` (taking host input) and returns; calling it any number of times is harmless |
| Event delivery during settle | after every `settle` round the script host calls `agentHost.Advance()` at T (above), so the runtime events recorded by the round's statements are delivered at once: the runtime's bounded event buffer cannot overflow from script activity, and the trace is in execution order |
| Infinite same-time processing | an execution may run at most **100,000 work units at one logical time** (§17, *Work units*); exceeding it fails that execution with error 1050 (*Limit exceeded*). The count is kept per execution (a handler run is an execution of its own) and resets when T advances; other executions are unaffected. A loop of zero-duration requests or of `Sleep 0` therefore fails instead of freezing the host. An error 1050 from this limit fails the execution: `On Error` does not catch it (other errors 1050, §17, can be handled) |
| Disposal during advance | a host callback (a listener, a host method, the character resolver) may dispose an instance or the script host while `advance` runs. The disposal takes effect at once at T (§9.6, §9.7): the disposed instances' executions unwind as cancelled at their next statement or blocking point; a request one of them submits afterwards is cancelled at T as the owner's cancellation, a host call it would wait for receives the cancellation signal, and `LoadCharacter` loads nothing. Disposing an instance lets the advance continue for the others. Disposing the script host ends the advance: no further `settle` round runs, the clock and the agent host are not advanced further, and `advance` returns the events produced so far with `reachedTarget` false. Later calls are misuse (`disposed`); host input delivered after the disposal is ignored |
| Partial advance | one `advance` call runs at most **1,000,000 work units** over all executions of the script host (a host setting of the script host, default 1,000,000; an instance's lowered limits do not change it). Running out fails nothing: the advance stops at a statement boundary and returns with T ≤ target and `reachedTarget` false. The next `advance` continues exactly where it stopped, at the same logical time and in the same order, so outcomes never depend on how the host splits time into `advance` calls |

**Trace order.** The events returned by one `advance` are, for each step t: the runtime events of `agentHost.Advance()` at t, then the
runtime and script events caused by statements run in `settle` at t, in execution order (the runtime events of each `settle` round
are delivered by the `agentHost.Advance()` at T that ends the round). Conformance fixtures compare this order.

Host input is the one source of timing that a script cannot make independent of the host's tick rate (it is stamped with T);
conformance fixtures give input times explicitly (CF §13.5).

**Host adapters.** These rules bind every platform host that runs scripts:

* While a script host is attached to an `AgentHost`, the application advances the **script host** (`scriptHost.advance(now)`) from
  its render loop or timer exactly where it would otherwise call `agentHost.Advance()`, and never calls `agentHost.Advance()` or sets
  the manual clock itself. The script host returns every runtime event of the frame, so presentation code consumes the same events as
  before.
* The script host steps the clock only by the algorithm above (to Sleep deadlines, to the times R2 reports while a request is awaited,
  and finally to `now`). An implementation must not step the clock in fixed increments in production; an SDK without R2 cannot run
  scripts.
* All script work happens inside `advance`, within the work-unit limits above: `run` only creates the execution, whose first
  statement runs in the next `settle` (also `advance(T)`), while `cancel` and `dispose` take effect at once (§9.6, §9.7). A waiting
  script holds no thread, and the interpreter never blocks the caller's thread: a host never waits for a script synchronously.
* Character input (`reportClick`, `reportDoubleClick`), host object events and host call completions take the processed time T at
  which the host delivers them (above), whether between two `advance` calls or from a callback during one.
* *Note:* the reference SDKs provide a one-line attachment of a script host for each of their platform hosts (WPF, Blazor, browser,
  Apple); headless hosts and conformance runners call `scriptHost.advance(target)` directly.

### 9.4 Parallel blocks

```vb
Parallel                      ' every branch must finish
Branch
    Owl.Speak "I will count."
    Owl.Play "Count"
Branch
    Fox.MoveTo 400, 120
    Fox.Play "Listen"
End Parallel

Parallel Any                  ' the first branch to finish cancels the others
Branch
    Owl.Speak "Take your time, I will wait here."
    Owl.Play "Waiting"        ' a looping animation
Branch
    Wait For Editor.RunFinished
End Parallel
```

**Structure and scheduling.**

| Aspect | Rule |
|---|---|
| Form | `Parallel` or `Parallel Any`, then 2 … 8 `Branch` sections, then `End Parallel`. Nothing may stand between `Parallel` and the first `Branch` |
| Creation | before any branch runs, the storage check below is made; then branches start in source order at the logical time of the `Parallel` statement, each running until its first blocking point before the next starts. Once a branch has failed, or a `Parallel Any` branch has finished normally, the remaining branches do not start; otherwise the outcome of the block is decided in the `settle` round after its branches finish |
| Scheduling | cooperative, without native threads: whenever several branches are runnable in the same `settle` round they run in source order (depth first for nested blocks), each until its next blocking point. The interleaving is a function of the program and the logical timeline only |
| Completion of `Parallel` | when every branch has finished |
| Completion of `Parallel Any` | when one branch finishes normally; the others are **cancelled** at that logical time, in source order: their pending requests are cancelled gracefully (`CancelledByCaller`), their `Sleep`, `Wait For` and host calls are abandoned (host calls receive cancellation; a `Wait For` consumes nothing). If several branches finish in the same `settle` round, the first in source order wins. Writes already made by cancelled branches remain (no rollback). Cancelling the losers is not an error |
| Nesting | up to depth 4 (`nesting-too-deep`); a nested block runs inside its branch; its branches are part of that branch for every rule below |
| Calls | branches may call procedures and functions, including ones that contain `Parallel` |
| `DoEvents`, `End` | not allowed in a branch or in a procedure called from one (`invalid-in-branch`, checked over the call graph) |

**Shared state.** Reads are always allowed: the interleaving is deterministic, so a read sees a deterministic value. **Writes** are
restricted so that no storage is written by two branches of one block.

| Storage | Rule |
|---|---|
| Storage unit | a scalar variable, a whole array (any element, `ReDim`, `Erase`, array assignment), a whole record variable (any field), an object variable (`Set`) |
| Write set of a branch | every storage unit declared **outside** the block that the branch writes: directly, through procedures it calls (their module-variable and `Static` writes), and through `ByRef` arguments whose parameters the callee may write (§7.4). Computed statically over the call graph |
| Static rule | the write sets of two branches of one block must not share a storage unit named the same way (`branch-assignment`). A `Static` local written by a procedure that two branches call is a shared unit (`branch-assignment`) |
| Run-time rule | names can alias (`ByRef` parameters of the enclosing procedure, element references). At the `Parallel` statement the engine **resolves** each branch's write set to storage locations (a `ByRef` parameter to the location it refers to; an element reference to its array) and raises error **1032** (*Storage in use by another branch*) at the `Parallel` statement, before any branch runs, if two branches' resolved sets intersect. Inside a branch, a write to a location resolved for another branch therefore cannot occur |
| Locals of a branch | variables declared inside a branch's code are branch-local (procedure scope still applies: a `Dim` inside a branch is a procedure variable, and the static rule treats it as written only by that branch if only that branch writes it) |
| Static locals and module variables | covered by the rules above |

**Objects, events and services.**

| Aspect | Rule |
|---|---|
| Character leases | an **ordinary operation** — a request method or a property write — leases the character (by agent identity) to the branch until `End Parallel`; a lease held by a branch passes into a nested block and is then held by the one inner branch that uses it, and at the nested block's `End Parallel` the leases of its branches pass to the enclosing branch. Two branches naming the same character variable for ordinary operations is the static error `character-conflict`; the same agent reached through two variables, array elements or fields is error **1030** (*Object busy*) in the second branch at its first ordinary operation |
| Control operations | `Stop`, `StopAll` and property **reads** need no lease and may target a character leased to another branch of the same execution. Ending another branch's request by `Stop`/`StopAll` lets that branch continue without error (§8.3). `DismissBalloon` is an ordinary operation |
| Host objects | a method call or property write on a host object leases it like a character (same static `character-conflict` code, error 1030 at run time), so a host never receives concurrent calls on one object from one execution. Property reads need no lease |
| Event consumption | two branches of one block must not wait for the same event kind (`event-observed-twice`); handlers never run inside a `Parallel` (no `DoEvents`) |
| Random numbers | one generator per instance; draws happen in the deterministic interleaving order |
| Errors | an unhandled error in a branch cancels the other branches (as losing branches are cancelled) and is then raised at the `Parallel` statement in the enclosing procedure, where `On Error` can handle it. If several branches fail in the same `settle` round, the first in source order is raised; the others are reported to the host as `script-error` events (`handled` false) and discarded, each before the first is raised. The raised error keeps the statement and branch path where it occurred. Errors handled inside a branch stay there. Each branch has its own `Err` (§12.2), cleared when the branch starts |
| Cancellation | cancelling the execution cancels every branch, innermost blocks first |

*Rationale.* `Parallel`/`Branch` reads like `Select Case`/`Case` and needs no threads, futures or request handles. `Parallel Any` covers
scoped cancellation ("talk until the user does something"), timeouts (a branch with `Sleep`) and races with one construct.

### 9.5 Events

**Sources and subscription.** A module-level `Dim WithEvents x As T` makes the events of the object in `x` observable, where `T` is
`Character` or a host interface type with events (§10.2). An event *kind* (variable and event name) is **observed** when the script
contains a handler for it or a `Wait For` naming it — known statically. Observing one kind both ways is `event-observed-twice`.

| Aspect | Rule |
|---|---|
| Subscription lifetime | from a `Set x = obj` until the next `Set x = …`, `Unload` of the character (which, unlike `Set`, leaves the variable's queued events in the queue, §8.2), or the end of the instance |
| Rebinding | **every** `Set` of a `WithEvents` variable — to another object, to `Nothing`, or to the same object again — ends the old subscription: pending events from that variable are removed from the queue (they are *stale*), and a new subscription starts if the value is not `Nothing`. Re-setting to the same object is therefore the way to discard old events before waiting for new ones |
| Queueing | an event of an observed kind is queued when the host delivers it (§9.3), even if no execution is running or the script has not yet reached its `Wait For`. Events that arrive **before** the corresponding `Wait For` are preserved. Events of kinds that are not observed are ignored |
| Ordering | one FIFO queue per instance, in delivery order; events delivered at the same logical time keep their delivery order |
| Consumption | each queued event is consumed exactly once: by starting its handler, by a `Wait For` that takes it, or by removal (rebinding, end of instance). `Wait For` takes the **oldest** event of its kind |
| Capacity | 64 events; when full, a new event is **dropped** and the host receives a `script-event-dropped` diagnostic (deterministic and never silent). Queueing and dropping happen when the input is moved into the instance at the next `settle` round (§9.3), at the time T the input was stamped with, in delivery order: the `script-event-queued` or `script-event-dropped` event is returned by the `advance` that moves it in (input delivered between two `advance` calls is moved in by the next one, before anything else runs). Input for an instance that has ended or was disposed by then is discarded without an event (§9.7) |
| Multiple instances | each instance has its own queue; an object bound to several instances delivers each event to every instance that observes it |
| Events during a host callback | an event the host delivers synchronously from inside a host call or a `RaiseEvent` listener is queued at time T like any other and is processed after the current statement; it never interrupts it |
| Events while another execution is active | queued; their handlers wait until the instance is idle or the active execution calls `DoEvents`; a `Wait For` in the active execution may take them |

**Handlers** (**VB6** naming): `Private Sub Owl_Click()`, `Private Sub Editor_LineChanged(ByVal Line As Long)` — the variable name, `_`,
the event name; the parameters match the event's types and are `ByVal` (`handler-signature` otherwise). Handlers run as **executions of
their own**:

* When the instance is **idle** (no execution active) and the queue holds an event with a handler, the oldest such event is consumed
  and starts its handler. Handlers therefore run one at a time, in arrival order, never inside another execution.
* `DoEvents` (**Difference**: in VB6 it yields to the operating system and lets any handler run reentrantly) runs the handlers of the
  events queued **at that moment**, one after another in queue order, then continues; each handler it runs is an execution of its
  own (its own execution number, call depth starting at 1). Events that arrive
  meanwhile wait for the next opportunity. It is an error inside a handler (`invalid-doevents`) and inside a branch
  (`invalid-in-branch`, §9.4, which takes precedence when both apply), both checked over the call graph, so no handler ever runs
  inside another handler or a branch.
* An event that arrives while its handler is running is queued and handled afterwards.
* **Handler failures:** an unhandled error ends that handler execution only (status `failed`, reported to the host); the instance stays
  usable and the next handler can run. A handler run by `DoEvents` that fails unhandled does not fail the execution that called
  `DoEvents`: the failure is reported and `DoEvents` continues with the next handler.
* **Cancellation:** the host can cancel a handler like any execution; its event has already been consumed. Cancelling an execution that
  waits in `Wait For` consumes nothing.

**Explicit waits** (**Extension**): `Wait For Editor.RunFinished` suspends until an event of that kind is in the queue, then consumes
the oldest one. Arguments can be captured into declared variables of exactly the event's parameter types:
`Wait For Editor.AnswerChecked(Correct)`. `Wait For` never runs a handler. An event that arrived early is taken at once. A timeout is a
race with `Sleep` in `Parallel Any`.

**Raising events to the host** (**VB6** syntax): `Event Finished(ByVal Score As Long)` at module level and `RaiseEvent Finished(42)` in
code. The host's listener is called synchronously at that point with scalar values; `RaiseEvent` does not block. A listener must not
start an execution of the same instance (it is busy: `instance-busy`); it may deliver input, which is queued (above).

### 9.6 Request ownership and cancellation

* Every request submitted by an execution belongs to it. **Cancelling an execution** (the host's `cancel()`, losing a `Parallel Any`,
  `End`) cancels its pending and running requests gracefully (`CancelledByCaller`), abandons its waits and host calls (host calls receive
  a cancellation signal), unwinds without running `On Error` handlers and ends the execution with status `cancelled`. **Cancellation is
  not an error:** `On Error` cannot catch it and `Err` is not set. Cancellation is honoured at once when the execution is waiting, and
  otherwise at its next blocking point or within 1,000 statements.
* A request cancelled by anyone else — the host interrupting the character, a `StopAll` by the host, `Unload` from another execution,
  disposal — raises error 1020 (*Request cancelled*) in the execution that waited for it; the script may handle it.
* A request that fails raises the error of its failure code (§12.3, 1001–1011); `refused` and any failure code outside that table
  raise error 1012.
* Cancelling one execution never touches another one or the host's own requests.

### 9.7 End of the instance

`End` (or the host disposing the instance) cancels the active execution as in §9.6, clears the event queue, unloads the script-owned
characters and makes the instance refuse further entries (`instance-ended`). Host-bound characters are untouched.

### 9.8 Determinism

For the same script, characters, entry, arguments, instance seed, host bindings and **timed host input**, every implementation must
produce the same requests with the same arguments and logical times, the same variable values, the same `Rnd` draws, the same errors,
the same script events (§16.4) and the same trace order (§9.3). Nothing in the language reads a wall clock, the locale, the platform's
random source, the platform's mathematical library or the file system. The results do not depend on how the host splits time into
`advance` calls, including where the per-advance budget stops an advance (§9.3, *Partial advance*).

## 10. Host integration

### 10.1 Session API

Language-neutral operations; each SDK uses its own naming conventions and idioms (for example `Task`, `Promise` or `async`); only misuse (a missing tree, a call on a disposed instance) throws.

| Operation | Meaning |
|---|---|
| `parse(text, limits) → { tree?, diagnostics }` | lexical and syntactic analysis; never throws for problems in the text |
| `validate(tree, environment?) → diagnostics` | static validation (§16.3); with an environment also resolution of characters, resources and host interfaces |
| `createScriptHost(agentHost, manualClock)` | the object the application advances instead of the `AgentHost` (§9.3); requires R1 and R2 |
| `scriptHost.createInstance(tree, bindings, { seed = 0, limits }) → instance` | binds `HostCharacter` names, host objects and the resolver; refuses with diagnostics if a binding the script needs is missing (`host-object-missing`, `interface-mismatch`) |
| `instance.run(entry = "Main", arguments) → execution` | starts an entry; `instance-busy`, `unknown-entry`, `argument-missing`, `argument-unknown`, `argument-type` |
| `instance.reportClick(agent)`, `instance.reportDoubleClick(agent)` | character input events from the player (§8.3), delivered as host input (§9.3) |
| `instance.dispose()` | as `End` (§9.7) |
| `scriptHost.advance(target)` | §9.3; returns the events, the processed time T ≤ target and `reachedTarget`, false when the per-advance budget stopped the advance before the target (*Partial advance*), when an instance is suspended by the debugger (*Paused execution*) or when the script host was disposed during the advance |
| debugger hooks | `setBreakpoints(statementIds)`, `suspend`, `cancelSuspend`, `suspendPending`, `resume`, `stepInto`, `stepOver`, `stepOut`, `contexts()`, `frames(execution)`, `frames(context)`, `moduleVariables()`, `elements(array, start, count)` (§16.2, §16.6) |
| `analyze(tree, environment?) → model` | the semantic model of a parsed tree for editors and other tools (§16.7); never runs the script |

| Execution member | Meaning |
|---|---|
| `entry`, `status` (`running`, `completed`, `failed`, `cancelled`, `ended`), `error` (number, description, source, statement, call stack) | state |
| `cancel()` | §9.6; false when already finished |
| `completion` | awaitable result; never faults |

The instance reports **script events** (§16.4) and the events the script raises (`RaiseEvent`) to listeners the host registers.

**Host misuse and listener exceptions.** Host state (request resolution, execution completion, request cancellation, `completion`) is
updated before listeners run; an exception thrown by a listener then propagates out of `advance`, and the host stays consistent. A
reentrant `advance`, or other host misuse, inside a host callback (a host call, a listener) propagates as misuse; it is not turned into
error 1060.

**Strings from the host.** A string from the host longer than the instance's string limit (§17) is: in a host call result or a property
value, error 1060; in an entry argument, the refusal `argument-type`; in an argument of `ScriptHostObject.RaiseEvent`, misuse (throws).

**Object identity.** Leases (§9.4) and handles are per object identity: one host object bound under two names is one object with one
lease, and one agent bound under two `HostCharacter` names is one character.

### 10.2 Host objects

A host exposes application functionality as **host objects** with **interfaces** it registers. The script names the interface as a type
and obtains the object by a constant binding name:

```vb
Dim WithEvents Editor As CodeEditor

Public Sub Main()
    Set Editor = HostObject("editor")
    Editor.HighlightLine 5
    If Editor.LineCount() > 20 Then Owl.Speak "That is a long program."
End Sub
```

An **interface description** is data the host supplies (to the validator in editors and the CLI, and at `createInstance`). It is
parsed strictly: a description that is not valid JSON of the form below, or that has a duplicate key in any object, is
`interface-invalid` (§16.3):

```json
{
  "interface": "CodeEditor",
  "members": [
    { "name": "HighlightLine", "kind": "sub", "parameters": [ { "name": "Line", "type": "Long" } ] },
    { "name": "ShowHint", "kind": "sub", "optional": true,
      "parameters": [ { "name": "Message", "type": "String" }, { "name": "Seconds", "type": "Integer", "default": 5 } ] },
    { "name": "LineCount", "kind": "function", "parameters": [], "returns": "Long" },
    { "name": "CurrentLine", "kind": "property", "type": "Long", "access": "read" },
    { "name": "ReadOnly", "kind": "property", "type": "Boolean", "access": "readwrite" }
  ],
  "events": [
    { "name": "RunFinished", "parameters": [ { "name": "Success", "type": "Boolean" } ] },
    { "name": "LineChanged", "parameters": [ { "name": "Line", "type": "Long" } ] },
    { "name": "TextChanged", "parameters": [] }
  ]
}
```

| Aspect | Rule |
|---|---|
| Declaration | the interface name is a type (`Dim x As CodeEditor`); `HostObject("name")` with a constant name returns the bound object; the host must have bound an object of that interface (`host-object-missing`, `interface-mismatch` at `createInstance`) |
| Types | parameters, results, properties and event arguments are scalar types (`Byte`, `Integer`, `Long`, `Single`, `Double`, `Boolean`, `String`); parameters are by value; optional parameters have defaults. The SDK converts host values to the declared type with §6.2 rules and checks them (a host value out of range completes the call with error 1060) |
| Methods (`sub`, `function`) | called with the §7.3 rules. A call is a **blocking point**: the host may complete it at once or later; the script continues when it completes |
| Properties | reads and writes are synchronous (the host answers at once); a read-only property cannot be assigned (static). A property read whose value is not finite raises error 6 |
| Cancellation | the host receives a cancellation signal with every call; after cancellation a late completion is ignored |
| Failures | the host completes with an error: number 20,000–29,999 and a description, or no number (then 1060). Raised in the script as a run-time error with `Err.Source` = the binding name |
| Optional members | a member marked `optional` may be absent from a particular host; calling it there is error 438 (*Object doesn't support this property or method*, VB6), so a script can use it under `On Error Resume Next`. No host call is made: there is no `script-host-call` event and no host call number is used (§16.4) |
| Name resolution | members are resolved by the validator against the interface (`unknown-member`); without the interface (validation without an environment) host members are reported as unchecked, never as valid. Which type names are host interface types, and when an undescribed one is `unknown-type`, is stated in §5.1 |
| Excluded | no reflection, no `CallByName`, no generic `Host.Invoke(name, …)`, no objects returned from host calls, no dynamic code |

### 10.3 Resources

| Function | Result |
|---|---|
| `LoadResource("id")` | a `Resource` for the resource `id` of the script's pack, or of the host's resource provider for a script outside a pack; the language variant is chosen by the pack (CP §9). Missing: error 1040. The bytes are read and verified when first used (`Speak`, `LoadResString`); an entry that fails its integrity or content check is error 1042 at that use (CP §10.2), and so is any exception from the resource's read function, on every path that reads it |
| `LoadResString("id")` | the text of a `text/plain` or `text/markdown` resource, decoded as UTF-8; a leading UTF-8 byte-order mark is not part of the text (VB6 name for reading a string resource). Wrong type: 1041; invalid entry: 1042; longer than 65,536 scalar values: 14 |

`Resource` has read-only properties `Name` (the id) and `MediaType`. The id must be a constant expression (`dynamic-name`). `Speak`
accepts `Audio:=` resources of type `audio/wav` (recorded speech, RT §16.1) and `audio/mpeg` (R3, RT §16.5; CP §8); other types are error 1041. Scripts never
see paths or bytes. For `audio/mpeg` the logical speech duration is the resource's declared `durationMs`, never the decoded length
(CP §8.1); the `Speak` request itself ends when the character has left its speaking animation (RT §4.1), which may be after that
duration. A resource provider outside a pack declares that duration for every `audio/mpeg` resource (an integer 0 … 600,000 ms, the
runtime's range, RT §16.5; a pack allows 1 … 600,000, CP §5.5) and for no other type; a provider that breaks this is host misuse.

## 11. Built-in functions and constants

All built-ins are **pure** except `Rnd` and `Randomize` (generator state), the object functions of §8.1 and §10.3, and the character
and host members. The `$`-form names (§4.2) may be written with or without `$` (`Left`, `Left$`), with the same meaning (VB6
distinguishes Variant and String results; there is no Variant here); `String$` is always written with `$`. Built-in functions and
`Randomize` take **positional arguments only**: a named argument to them is the static error `unknown-argument`; the usual
`missing-argument` and `too-many-arguments` apply. Invalid arguments raise error 5 unless stated otherwise. Numeric arguments are
converted to the parameter type with §6.2 rules; an argument of the wrong kind (a String for a numeric parameter of a function that
does not accept strings, a Boolean for a numeric parameter, an object or array where a scalar is expected) is `type-mismatch`.
**Order of run-time errors:** every argument check (error 5, and error 6 of an argument conversion) of a built-in is made before the
length of its result is checked (error 14, a result over 65,536 scalar values, §6.1).

### 11.1 Strings

Positions and lengths are `Long` and count Unicode scalar values; the first position is 1.

| Function | Rule |
|---|---|
| `Len(s)` | number of scalar values. (`Len` of a number is not supported.) |
| `Left$(s, n)`, `Right$(s, n)` | the first / last `n` values; `n` ≥ length gives `s`; `n` < 0 is error 5 |
| `Mid$(s, start[, length])` | `start` ≥ 1 and `length` ≥ 0 (else 5); `start` past the end gives `""`; `length` omitted or past the end gives the rest |
| `InStr([start,] s, find)` | `start` ≥ 1 (default 1, else 5). If `s` = `""` → 0; else if `start` > `Len(s)` → 0; else if `find` = `""` → `start`; else the first position ≥ `start` where `find` occurs, or 0. Binary comparison |
| `InStrRev(s, find[, start])` | `start` = −1 (default, meaning `Len(s)`) or ≥ 1 (0 and values below −1 are 5). If `s` = `""` → 0; if `start` > `Len(s)` → 0; if `find` = `""` → `start`; else the largest position p with p + `Len(find)` − 1 ≤ `start` where `find` occurs, or 0 |
| `UCase$(s)`, `LCase$(s)` | Unicode **simple** case mapping (one scalar to one scalar) of Unicode 15.1.0 `UnicodeData.txt` (SHA-256 `2fc713e6a31a87c4850a37fe2caffa4218180fadb5de86b43a143ddb4581fb86`): each scalar is replaced by field 12 (`Simple_Uppercase_Mapping`) or field 13 (`Simple_Lowercase_Mapping`) of its line, and kept when that field is empty or the scalar has no line (1,450 and 1,433 mappings). Each scalar is mapped on its own: no `SpecialCasing.txt`, no context (final sigma), no normalization, so the length never changes; independent of locale (**Difference**: VB6 uses the system locale; `UCase$("ß")` stays `"ß"`) |
| `Trim$`, `LTrim$`, `RTrim$` | remove U+0020 spaces only |
| `Space$(n)` | `n` spaces; `n` < 0 is 5; `n` > 65,536 is 14 |
| `String$(n, c)` | `n` copies of `c`, which is a String (its first scalar; `""` is 5) or a numeric code point; `n` < 0 is 5; `n` > 65,536 is 14 |
| `Replace(s, find, repl[, start[, count]])` | VB6 semantics: the result is `Mid$(s, start)` (default `start` 1) in which the first `count` (default −1 = all) non-overlapping occurrences of `find`, from left to right, are replaced; `find` = `""` returns `Mid$(s, start)`; `start` past the end returns `""`. `start` ≥ 1 and `count` ≥ −1 are always checked (else 5), also when `find` is `""` or `start` is past the end; a result over 65,536 scalar values is 14 |
| `Asc(s)` | the code point of the first scalar, as `Long`; `""` is 5 (**Difference**: VB6 `Asc` uses the ANSI code page; this is VB6's `AscW` for the BMP) |
| `Chr$(n)` | the scalar with code point `n`; surrogates and values outside 0 … &H10FFFF are 5 |
| `StrComp`, `Format$`, `Split`, `Join`, `StrReverse`, `LSet`, `RSet`, `Mid$` statement, `Like` | deferred (§19) |

### 11.2 Conversion and parsing

A **number string** is, after removing leading and trailing spaces and tabs: an optional `+` or `-`, then digits with an optional `.`
and optional fraction digits (a trailing `.` is allowed: `"5."`), or `.` and digits, then an optional exponent `E` or `e` with optional
sign and digits; or `&H` (or `&h`) with 1–8 hexadecimal digits in either case; or `&O` (or `&o`) with 1–11 octal digits. No sign may
precede `&H` or `&O`. Hex and octal are 32-bit two's complement, as literals; an octal value above `&O37777777777` is error 6.
Decimal text is converted to the **nearest Double** (correct rounding, ties to even); a value whose magnitude rounds beyond the
largest finite Double is error 6, and one that underflows gives ±0 or a subnormal (the sign as written). These errors apply in
`CByte` … `CDbl`, `CBool` and `Val`.

| Function | Result type | Rule |
|---|---|---|
| `CByte(x)`, `CInt(x)`, `CLng(x)` | Byte, Integer, Long | numeric x: §6.2 (Banker's rounding, error 6 out of range). String: must be a number string (else 13), converted to Double, then §6.2. Boolean: `True` → −1 (`CByte(True)` is error 6), `False` → 0 |
| `CSng(x)` | Single | numeric: §6.2. String: a number string (else 13), converted to the nearest Double and then to the nearest Single (two defined roundings). Boolean: −1 / 0 |
| `CDbl(x)` | Double | numeric: exact. String: a number string (else 13). Boolean: −1 / 0 |
| `CBool(x)` | Boolean | numeric: `x <> 0`. String: after removing leading and trailing spaces and tabs, `"True"` or `"False"` (ASCII case-insensitive), or a number string (`<> 0`), else 13 |
| `CStr(x)` | String | integer types: decimal with `-` for negatives. Single and Double: §11.3. Boolean: `"True"` / `"False"`. String: unchanged |
| `Str$(x)` | String | numeric: `CStr(x)` preceded by a space when `x` ≥ 0 (VB6 and Turbo Basic: the sign position); `Str$(-0)` = `" 0"` |
| `Val(s)` | Double | VB6 semantics: all spaces, tabs, CR and LF are removed, then the longest prefix that is a number string is converted; no prefix gives 0. A hexadecimal prefix ends after 8 digits and an octal prefix after 11 (`Val("&H123456789")` = `&H12345678`). `Val("12 34abc")` = 1234. `Val("&HFFFF")` = 65535 (**Difference**, as literals). `Val("-0")` = −0 |
| `Hex$(n)`, `Oct$(n)` | String | of `CLng(n)`: uppercase hexadecimal / octal of the 32-bit two's complement value without leading zeros (`Hex$(-1)` = `"FFFFFFFF"`, `Hex$(0)` = `"0"`). (**Difference**: VB6 formats an Integer argument with 16 bits) |
| `CCur`, `CDec`, `CDate`, `CVar`, `CLngLng` | — | not available (types not in version 1) |

### 11.3 Formatting of numbers

`CStr` (and therefore `&`, `Str$`) formats without reference to any locale. Integer types: decimal digits with a leading `-` for
negative values. Single and Double, with **P** = 7 significant digits for Single and 15 for Double:

1. 0 and −0 give `"0"`.
2. Otherwise the **exact** binary value is rounded to P significant decimal digits (round half to even on the exact value), giving
   digits d₁…dₖ without trailing zeros and a decimal exponent e with value = d₁.d₂…dₖ × 10^e.
3. If −5 ≤ e < P: plain notation — the digits with a `.` where needed, a leading `0.` and zeros for e < 0, no trailing `.` or zeros:
   `0.5`, `3.25`, `0.00001`, `123456789012345` (Double), `1234567` (Single).
4. Otherwise scientific notation: d₁, then `.` and the remaining digits if k > 1, then `E`, a sign, and at least two exponent digits:
   `1E+15`, `1.5E-07`, `-2.5E+100`.
5. A `-` precedes negative values.

`CStr(CSng(0.1))` = `"0.1"`; `CStr(CDbl(CSng(0.1)))` = `"0.100000001490116"`. The decimal separator is always `.`. The exact decimal
expansion needed in step 2 is computed with integer arithmetic (every binary32 and binary64 value has a finite decimal expansion);
platform formatting routines must not be used. *Note:* MS-VBAL 5.5.1.2.4 also uses 7 (Single) and 15 (Double) integral significant figures and switches to
scientific notation when the integer part has more digits than that, as step 3 does (e < P). It does not define a switching point for
small magnitudes, rounding, or the fraction digits of a Single consistently (V-3); those parts of this section are CharacterScript's own,
and the locale-independent format is a **Difference** (VB6 follows the regional settings).

### 11.4 Mathematics

| Function | Parameter → result | Rule | Class (§6.9) |
|---|---|---|---|
| `Abs(x)` | any numeric type → the same type | `Abs` of the minimum Integer or Long is error 6 | exact |
| `Sgn(x)` | numeric → Integer | −1, 0 or 1 (VBA: Integer) | exact |
| `Int(x)`, `Fix(x)` | integer types → same; Single → Single; Double → Double | `Int` rounds toward −∞, `Fix` toward 0 (`Int(-99.8)` = −100, `Fix(-99.8)` = −99); a zero result has the sign of x (`Fix(-0.5)` = −0) | exact |
| `Round(x[, digits])` | integer types → same; Single → Single; Double → Double | `digits` 0 … 15 (default 0, else 5). The exact binary value of x × 10^digits (computed exactly, not in floating point) is rounded to an integer, half to even, and the result is the value of the result type nearest to that integer ÷ 10^digits. `Round(2.5)` = 2, `Round(0.125, 2)` = 0.12, `Round(2.675, 2)` = 2.67 (2.675 is stored as 2.67499…); a zero result has the sign of x (`Round(-0.4)` = −0) | exact |
| `Sqr(x)` | Double → Double | IEEE 754 square root (correctly rounded on every platform); `Sqr(-0)` = −0; x < 0 is error 5 | exact |
| `Sin(x)`, `Cos(x)`, `Tan(x)` | Double (radians) → Double | \|x\| ≤ 500,000, else error 5 (**Restriction**, D-14). An infinite `Tan` result would be error 6; the algorithm never produces one in this range (V-7, verified: the largest magnitude is about 1.6156E+18) | specified algorithm |
| `Atn(x)` | Double → Double | arctangent in (−π/2, π/2) | specified algorithm |
| `Log(x)` | Double → Double | natural logarithm; x ≤ 0 is error 5 (VB6) | specified algorithm |
| `Exp(x)` | Double → Double | eˣ; x > 709.782712893383973096 (the Double with bits `40862E42FEFA39EF`) overflows and is error 6; `Exp` of exactly that value is 1.7976931348622732E+308; underflow gives 0 or a subnormal | specified algorithm |
| `a ^ b` | §6.4 | | specified algorithm |
| `Pi` | constant Double | 3.141592653589793 (the Double nearest π); read-only (**Extension**, D-16) | exact |

Arguments of other numeric types are converted to Double exactly. No function returns NaN or infinity: every case that would is an
error above.

**Algorithm (D-14).** `Sin`, `Cos`, `Tan`, `Atn`, `Log`, `Exp` and `Pow` (`^`) are defined as the results of the **fdlibm 5.3**
algorithms (Sun Microsystems; freely redistributable with its notice preserved): `sin`, `cos` and `tan` with `__kernel_sin`,
`__kernel_cos`, `__kernel_tan` and the argument reduction `__ieee754_rem_pio2`, of which only the medium-range path is reached for
arguments within the limit of the table above; `atan`; `__ieee754_log`; `__ieee754_exp`; `__ieee754_pow`. They are evaluated in IEEE
binary64 with round to nearest and gradual underflow (subnormal operands and results are kept: no flush-to-zero or
denormals-are-zero mode), **without** fused multiply-add, contraction or extended precision, and with every constant taken
bit for bit from fdlibm 5.3. The error cases of this section and of §6.4 are decided before the algorithm runs; a result that is
infinite is error 6, so no function returns NaN or infinity. Each SDK contains one port of these functions; the conformance suite
compares their results bit for bit (CF §15, group S05) and against the vectors `vectors/MathVectors.json` (CF §12.5). Their accuracy
is better than one ulp (the largest error measured over the vectors is 0.785 ulp by `tools/math-vectors/accuracy.py`; the results
are not correctly rounded), which is far below anything a character script can show; the reason for a shared algorithm is identity
across platforms, not accuracy.

The following properties of this algorithm are relied on by the rules above (§20.2): exact integral powers (V-6, §6.4, verified);
`Tan` never overflowing for |x| ≤ 500,000 (V-7, verified); the medium-range path of `__ieee754_rem_pio2` covering |x| ≤ 500,000
(V-8, verified: that path is taken when the high word of |x| is at most `0x413921FB`, that is for |x| < 1,647,100 — the fdlibm source
comment "2¹⁹·π/2" understates it); the licence terms (V-9, verified). Bit identity of the ports in C#, TypeScript and Swift (V-2) is
verified for .NET on arm64 only.

*Rationale.* Platform functions with a tolerance would be simplest, but results differ in the last bit between .NET, Apple libm and
JavaScript engines, and a tolerance cannot prevent different branches or request arguments (§6.9), so the determinism guarantee of
§9.8 would become false. A correctly rounded library (for example CORE-MATH) is identical by definition but several times larger and
harder to port. A shared fdlibm port is the smallest code that gives bit-identical results; it is the basis of the V8 and
SpiderMonkey implementations and uses only operations every platform has exactly.

### 11.5 Random numbers

Each instance has one generator, independent of the runtime's per-agent generators: **xoshiro128\*\***, seeded through **SplitMix64**
exactly as RT §3 specifies for agents, using the instance seed the host passes to `createInstance` (default 0).

| Statement / function | Rule |
|---|---|
| `Rnd` / `Rnd()` | draws one 32-bit word u (RT §3 `NextUInt32`) and returns (u >> 8) ÷ 16,777,216 as a **Single**, exactly representable, in [0, 1) with 24 significant bits (VB6's `Rnd` returns Single) |
| `Rnd(n)` | deferred (`not-supported`); VB6's argument forms (repeat, reseed) are replaced by `Randomize` |
| `Randomize seed` | `seed` is converted with `CLng`; the generator is reseeded with that value (its 64-bit two's complement, RT §3). The same seed always restarts the same sequence (**Difference** from VB6) |
| `Randomize` | reseeds with the instance seed (**Difference**: VB6 uses the system timer) |

`Randomize` is a built-in `Sub`: it is written with the ordinary call statement (`Randomize 7`, `Call Randomize(7)`).

`Int(Rnd * n)`: for an integer n ≥ 1, `Rnd * n` is a Single (Single × Integer) strictly below n, so `Int(Rnd * n)` is in 0 … n − 1.
Rounding the product to binary32 can move a few of the 2²⁴ values of `Rnd` to the next integer (for n = 6, `Rnd` = 13,981,013 ÷ 2²⁴
gives exactly 5), so each of the n results occurs with a frequency within a few parts in 2²⁴ of 1/n; `Int(Rnd * 6) + 1` is a die. The draw order is the
statement order (§6.8, §9.4). Historical sequences of Turbo Basic, PowerBASIC and VB6 are not reproduced.

### 11.6 Arrays, objects and constants

| Name | Rule |
|---|---|
| `LBound(a[, d])`, `UBound(a[, d])` | §5.2 |
| `LoadCharacter`, `HostCharacter` | §8.1 |
| `HostObject` | §10.2 |
| `LoadResource`, `LoadResString` | §10.3 |
| `True`, `False`, `Nothing` | literals |
| `vbCrLf`, `vbLf`, `vbTab` | the strings CR LF, LF and TAB (VB6 constants) |
| `Pi` | §11.4 |
| `Err` | the error object (§12.2) |

## 12. Errors

### 12.1 Classes

| Class | When | Reported as | Script can handle it |
|---|---|---|---|
| Parse | text cannot be read as CharacterScript | diagnostics (§16.3), the script cannot run | no |
| Static | names, types, rules of this document | diagnostics, the script cannot run | no |
| Resolution | characters, resources, host objects or interfaces missing at validation or `createInstance` | diagnostics; the instance is not created | no |
| Run-time | an operation fails during execution (§12.3) | `Err` | yes |
| Request failure | a runtime request ends `Failed` (RT §4.2) | `Err` 1001–1012 | yes |
| Host failure | a host member call completes with an error | `Err` 1060, 438 or 20,000–29,999 | yes |
| Cancellation | the execution or branch is cancelled (§9.6) | execution status `cancelled` | **no** — it is not an error |

**Fail-fast is the only policy.** Every run-time error, request failure and host failure stops the current procedure unless that
procedure handles it, and propagates to callers as in VB6; an unhandled error fails the execution, which cancels its requests. There are
no host policies or options that make failures non-fatal, and no failure becomes a silent success: **every** error, handled or not, is
reported to the host as a `script-error` event (`handled` = true or false, with number, statement and call stack, §16.4).

### 12.2 Statements (VB6)

| Statement | Rule |
|---|---|
| `On Error GoTo label` | enables a handler in the current procedure; `label` must be in the same procedure (`unknown-label`) |
| `On Error Resume Next` | in the current procedure, a statement that fails sets `Err` and execution continues with the next statement |
| `On Error GoTo 0` | disables the procedure's handler |
| every `On Error` statement, `Resume Next`, `Resume label` | also clears `Err` (VB6) |
| `Resume Next` | in an active handler: continues with the statement after the **resumption statement** (below) |
| `Resume label` | in an active handler: continues at `label` |
| `Resume` alone, `Resume 0` | `not-supported` (retrying a failed statement would re-submit requests) |
| `Err.Number`, `Err.Description`, `Err.Source` | the last error; `Number` 0 and the strings `""` when none. `Source` names the object an error concerns: for every error raised by an operation on a character (its requests and members, including 1020 and 1030, §12.3, and error 5 of `Unload` or of an invalid argument), the character's `Name` (§8.3); for every error raised by an operation on a host object (a call or a property access: host failures, 438, 1030, 1060, error 6 for a non-finite property value), its binding name; for `LoadCharacter` and `HostCharacter` (1031, and 1050 when too many characters are loaded), the id or name passed; for `LoadResource` and `LoadResString` and the use of a resource (1040, 1041, 1042), the resource id; for `Err.Raise`, the given source. Every other error (raised by the language itself: arithmetic, arrays, storage, limits other than the character count, `Sleep`, 1032, …) has `""`. `Description` is not normative (§12.3), except after `Err.Raise` with an explicit description, which it returns unchanged |
| `Err.Raise number[, source[, description]]` | raises an error; `number` 1 … 65,535 (else error 5); `source` and `description` default to `""`. Positional arguments only, like the built-ins (§11): a named argument is `unknown-argument`. `Err` has no other members (`unknown-member`) |
| `Err.Clear` | resets `Err` |

**The statement of an error** (in `script-error`, the execution's `error` and the debugger) is the innermost statement that raised it.
An error in a block header — an `If` or `ElseIf` condition, a `Case` item, the `Select Case` expression, the `For` bounds, a loop
condition, the `With` expression — names the block statement (`If`, `Select`, `For`, `Do`, `While`, `With`), not the clause. When the
frame of an entry or a handler cannot be allocated (§17.1), the execution fails with error 7 before its first statement; that error
has no statement (statement −1 in an implementation, `null` in conformance results, CF §13.4, §13.5).

**Where execution resumes.** The **resumption statement** of an error is the statement **of the procedure whose handler catches it**
that was executing when the error occurred:

* an error in the procedure's own statement: that statement;
* an error inside a called procedure (any depth) that the callee does not handle: the **call statement in the catching procedure**,
  including a call hidden inside an expression (a `Function` call in a condition, an argument, an index);
* an error in a block header (`If` or `ElseIf` condition, `Select Case` expression, `For` bounds, `Do`/`Loop` condition, `With`
  expression): the **whole block** is the statement, so `Resume Next` continues **after** `End If`, `End Select`, `Next`, `Loop` or
  `End With` (VB6 as specified: MS-VBAL 5.4.4.2 continues "at the statement immediately following the statement which caused the
  error", and a block `If`, `Select Case`, loop or `With` is one statement that ends with its closing keyword, MS-VBAL 5.4.2. *Note:*
  the VB6 implementation is reported to continue inside the block instead; that is not specified by MS-VBAL and not followed here).

The failing statement is abandoned at the point of the error: operands already evaluated (including `Rnd` draws, host calls and
requests) have happened, the assignment target is **not** written, and writes already made through `ByRef` references remain.

**Propagation.**

| Situation | Rule |
|---|---|
| Procedure calls | an error not handled in a procedure ends it (its frame is removed) and is raised in the caller at the call; the caller's handler applies, and so on up the call stack (VB6) |
| Recursive calls | each activation has its own handler state; an error is caught by the innermost activation with an enabled handler that is not already handling an error |
| Errors inside a handler | an error while a handler is active (before `Resume` or the end of the procedure) propagates to the caller (VB6) |
| Locks during a handler | locks held by `With` and by `ByRef` element references of the frame (§5.2, §7.4) stay held while an error handler of the same frame runs |
| `ByRef` arguments | writes made before the error remain in the caller's storage |
| Array operations | errors 7, 9, 10 leave the array unchanged (§5.2); an index error in an assignment target leaves everything unchanged |
| Functions in expressions | the enclosing statement fails as above |
| Host calls | the error is raised when the host completes the call with an error (at that logical time) |
| Character requests | the error is raised when the request ends `Failed` or is cancelled by someone else (1020), at that logical time; a failure at submission is raised at once |
| Blocking operations | the error is raised when the statement resumes; nothing else of the execution ran in between |
| `Parallel` branches | §9.4: each branch has its own handler state and its own `Err`; an unhandled error is raised at the `Parallel` statement |
| Event handlers | an unhandled error ends only that handler execution (§9.5) |
| `Exit Sub`, `Exit Function`, end of procedure | clear `Err` when a handler was active (VB6) |
| `Resume` outside a handler | error 20 (*Resume without error*) |

`Err` belongs to the current execution, and inside `Parallel` to the current branch: a value set in one branch is not visible in
another. Labels serve only `On Error GoTo` and `Resume` and stand only at the top level of a procedure or `Branch` body (§16.3, *Binder resolutions*); there is no plain `GoTo`. `Erl` is not supported (no line numbers); the error's
source location is in the error record and the `script-error` event.

### 12.3 Error numbers

| Number | Description (not normative) | Raised by |
|---|---|---|
| 5 | Invalid procedure call or argument | invalid arguments to built-ins and members; `Unload` of a host character; `Log` of x ≤ 0; `Sqr` of x < 0; non-real powers |
| 6 | Overflow | integer overflow, infinite Single or Double results, out-of-range conversions, `0 / 0` |
| 7 | Out of memory | storage allocation or a string write above the limits (§5.2, §17.1) |
| 9 | Subscript out of range | index outside the bounds; wrong number of indexes; elements or bounds of an array without storage; invalid `ReDim Preserve` |
| 10 | This array is fixed or temporarily locked | `ReDim`/`Erase`/array assignment of a locked array, or `ReDim`, `Erase` or array assignment of a fixed array received as a parameter |
| 11 | Division by zero | `/` (non-zero dividend), `\`, `Mod` |
| 13 | Type mismatch | conversion of a string that is not a number |
| 14 | Out of string space | a string over 65,536 scalar values |
| 20 | Resume without error | `Resume` outside a handler |
| 28 | Out of stack space | call depth over the limit |
| 91 | Object variable not set | use of `Nothing` |
| 438 | Object doesn't support this property or method | an optional host member the host does not provide |
| 1001–1005 | Animation not found / unavailable / invalid; State not found / unusable | request failure `unknown-animation`, `unavailable-animation`, `invalid-animation`, `unknown-state`, `state-unusable` |
| 1006–1012 | Resource failure; Queue full; Update limit; Transition limit; Effect duration; Random sample; Request refused | request failure `resource`, `queue-limit`, `update-limit`, `transition-limit`, `effect-duration`, `random-sample`, `refused` (1012 also for any other failure code, §9.6) |
| 1020 | Request cancelled | a request cancelled by someone other than its execution (§9.6) |
| 1030 | Object busy | a character or host object leased to another branch (§9.4) |
| 1031 | Character unavailable | `LoadCharacter`/`HostCharacter` failed; the character was unloaded |
| 1032 | Storage in use by another branch | aliased writes detected at a `Parallel` statement (§9.4) |
| 1040, 1041, 1042 | Resource not found; Resource type mismatch; Resource invalid (integrity or content check failed) | §10.3 |
| 1050 | Limit exceeded | the run-time limits of §17 and §9.3 |
| 1060 | Host call failed | a host failure without its own number |
| 20,000–29,999 | host-defined | host failures |

For request failures `Err.Source` is the character's `Name`; `Err.Description` should name the runtime failure code (informative: descriptions are not normative, §12.2). The VB6 numbers keep
their VB6 meaning; everything a VB6 programmer does not know has a number of 1,000 or more.

### 12.4 Examples

The first entry shows the run-time behaviour when the character's animations are not known statically (no environment, §16.3);
a validator that resolves `owl` reports the typo before the script runs (`unknown-animation`, §8.3).

```vb
' Fail-fast: an unknown animation stops the entry and the host is told why.
Public Sub Main()
    Set Owl = LoadCharacter("owl")
    Owl.Show
    Owl.Play "Dacne"          ' typo: error 1001, the execution fails, Owl.Speak never runs
    Owl.Speak "Done"
End Sub

' Explicit tolerance of a non-critical step.
Public Sub Greet()
    On Error Resume Next
    Owl.Play "Wave"           ' an older character may not have it
    If Err.Number = 1001 Then Owl.Play "Greet"
    On Error GoTo 0
    Owl.Speak "Hello!"        ' failures from here on are fatal again
End Sub

' Resume Next after an error in a called function: execution continues after the call statement here.
Public Sub Report()
    Dim Ratio As Double
    On Error GoTo Failed
    Ratio = Average(0)        ' Average divides by its argument: error 11 inside it
    Owl.Speak "Average is " & Ratio
    Exit Sub
Failed:
    Owl.Speak "There is nothing to average yet."
    Resume Next               ' continues with Owl.Speak "Average is 0" (Ratio was not written)
End Sub
```

## 13. Version 1 feature set

| Feature | v1 |
|---|---|
| `Byte`, `Integer`, `Long`, `Single`, `Double`, `Boolean`, `String`, `Character`, `Resource`, host interface types | included |
| `Dim`, `Const`, `Static`, module variables, default values | included |
| `If`, `Select Case`, `For`, `Do`, `While`, `Exit`, `With` | included |
| `Sub`, `Function`, `Call` rule, `ByRef` (default), `ByVal`, `Optional`, named arguments, recursion | included |
| Fixed, dynamic and multidimensional arrays (≤ 8 dimensions), `ReDim`, `ReDim Preserve`, `Erase`, `LBound`, `UBound`, array parameters, array assignment | included |
| Records (`Type … End Type`, D-13) | included |
| `Set`, `Is`, `Nothing`, `Unload`, explicitly registered host interfaces, explicit character and resource ownership | included |
| `WithEvents`, handlers, `Event`, `RaiseEvent`, `Wait For`, `DoEvents` | included |
| `Parallel`, `Parallel Any`, `Sleep` | included |
| `On Error`, `Resume Next`, `Resume label`, `Err` | included |
| Built-ins of §11, including `Sin`, `Cos`, `Tan`, `Atn`, `Log`, `Exp`, non-integral `^`, `CByte`, `CInt`, `CSng`, `Pi` (D-16) | included |
| Variant, Empty, Null, Currency, Decimal, Date, LongLong, extended precision, unsigned types other than Byte | deferred |
| User classes, `New`, `Property` procedures, `Implements`, collections, inheritance | out of scope |
| `GoTo`, `GoSub`, `On … GoTo`, line numbers | out of scope |
| `Resume` (retry), `Stop`, `For Each`, `Format$`, `Like`, `StrComp`, `Split`, `Join` | deferred |
| Console, files, graphics, sound statements, OS, network, memory, ports, COM, DLLs, reflection, dynamic code | out of scope (§17) |

## 14. Internal architecture

The implementation separates a **portable BASIC core**, which knows nothing about characters, from the **CharacterRuntime integration**.
They are namespaces or internal modules of one SDK module per platform — not a separate repository, package or framework — but the
core must not reference `CharacterAgent`, ACS parsing or rendering, so that it can be tested alone and reused later.

```
 ┌─────────────────────────────── portable BASIC core ────────────────────────────────┐
 │ Lexer ─► Parser ─► Syntax tree ─► Binder / semantic validator ─► Bound tree           │
 │                      (trivia)        ▲ object model: types and members                │
 │                                      │ supplied by adapters (no runtime types)        │
 │ Type and value system ◄── Built-in functions (incl. fdlibm port, formatting, Rnd)     │
 │ Interpreter: frames, interpreter-managed storage and references, branches,            │
 │              blocking points, error handling, limits, debugger hooks                  │
 │ Event dispatch: queues, handlers, Wait For, DoEvents                                  │
 │ Object binding port (abstract): members, leases, blocking calls                       │
 └───────────────▲──────────────────────────────────────────────▲────────────────────────┘
                 │                                              │
 ┌───────────────┴──────────────┐                ┌──────────────┴──────────────────────┐
 │ CharacterRuntime adapter      │                │ Host capability adapter              │
 │ Character/Resource types,     │                │ interface descriptions → types,      │
 │ requests, R1/R2, script host  │                │ host objects, events, RaiseEvent     │
 │ and clock (§9.3)              │                │ listeners, resolver                  │
 └───────────────┬──────────────┘                └──────────────────────────────────────┘
                 ▼
      CharacterRuntime Core (AgentHost, agents) ─► Acs
```

| Component | Responsibility | Depends on |
|---|---|---|
| Lexer, parser, syntax tree | tokens, concrete tree with comments and spacing, canonical form (§16) | nothing |
| Binder and semantic validator | symbols, types, conversions, static rules (§16.3), call-graph analyses (may-write, write sets, `invalid-in-branch`), resolution against an environment | syntax tree; object-model descriptions from the adapters |
| Type and value system | Byte/Integer/Long/Single/Double/Boolean/String semantics, conversions, formatting (§6, §11.3) | nothing |
| Built-in functions | §11, including the fdlibm port and the random generator | value system |
| Interpreter | executions, frames, branches, blocking points, errors, limits | bound tree, value system, storage, ports |
| Interpreter-managed storage | frames, arrays, records, references (§7.4), locks, `Parallel` write resolution | value system |
| Object binding | the abstract port through which members of `Character`, `Resource` and host types are bound and called | nothing (implemented by adapters) |
| Event dispatch | queues, subscription, handlers, `Wait For`, `DoEvents` (§9.5) | interpreter |
| Debugger hooks | breakpoints, stepping, frames and variables (§16.2) | interpreter |
| CharacterRuntime adapter | `Character` and `Resource` types and members, request submission and completion, leases on agents, the script host and its clock (§9.3) | CharacterRuntime Core |
| Host capability adapter | interface descriptions, host objects, host events, `RaiseEvent` listeners, the resolver | object binding port |
| Pack bridge | implements the CharacterPack script checker port (CP §12.2) with `parse` and `validate`; resolves `LoadResource`, `LoadResString` and `LoadCharacter` against an opened pack | the Script and Pack modules; it sits in the integration layer, so neither module depends on the other (*Note:* the .NET SDK ships it as the package `CharacterRuntime.ScriptPack`) |

## 15. Grammar

### 15.1 Notation and lexical rules

EBNF: `=` defines, `|` alternatives, `[ ]` optional, `{ }` zero or more, `"…"` a keyword or symbol matched **ignoring ASCII case**.
`NL` is the end of a logical line (a physical line end that is not a continuation, or the end of the file). Comments are removed by the
lexer: `'` to the end of the line anywhere outside a string, and `Rem` where a statement may start. Whitespace separates tokens and is
otherwise insignificant. Terminals:

```
IDENT      = letter { letter | digit | "_" }              (* not a keyword; ≤ 255 characters *)
STRFUNC    = ( IDENT | "String" ) "$"                      (* no space before "$"; only the $-form names of §4.2 *)
INTEGER    = digit { digit } | "&H" hexdigit { hexdigit } | "&O" octdigit { octdigit }   (* §4.2: 1–8 / 1–11 digits *)
FLOAT      = digits "." [ digits ] [ exponent ] | "." digits [ exponent ] | digits exponent
VERSION    = digits "." digits                             (* a FLOAT of exactly this form, §3.1 *)
exponent   = ( "E" | "e" ) [ "+" | "-" ] digits
STRING     = '"' { any scalar except '"' and line ends | '""' } '"'
LABEL      = IDENT ":"                                     (* first token of a line, nothing but a comment after it *)
```

### 15.2 Module

```
script         = { NL } version-line { module-line } ;
version-line   = "Version" VERSION NL ;                      (* major.minor, e.g. 1.0; missing: missing-version, §3.1 *)
module-line    = NL
               | "Option" "Explicit" NL                       (* "Explicit" is matched as a word, not reserved *)
               | const-stmt NL
               | "Dim" [ "WithEvents" ] var-decl { "," var-decl } NL
               | "Event" IDENT [ "(" [ param-list ] ")" ] NL
               | type-block
               | sub-proc
               | function-proc ;
type-block     = [ "Public" | "Private" ] "Type" IDENT NL { NL } field-decl NL { NL | field-decl NL } "End" "Type" NL ;
                                                              (* "Public Type": not-supported, §5.3 *)
field-decl     = IDENT [ "(" [ dim-list ] ")" ] [ "As" type-name ] ;   (* "()" without bounds: not-supported, §5.3 *)
sub-proc       = [ "Public" | "Private" ] "Sub" IDENT [ "(" [ param-list ] ")" ] NL body "End" "Sub" NL ;
function-proc  = [ "Public" | "Private" ] "Function" IDENT [ "(" [ param-list ] ")" ] [ "As" type-name ] NL body "End" "Function" NL ;
                                                              (* "Public Function": invalid-entry, §3.2 *)
param-list     = param { "," param } ;
param          = [ "Optional" ] [ "ByVal" | "ByRef" ] IDENT [ "(" ")" ] [ "As" type-name ] [ "=" expression ] ;
var-decl       = IDENT [ "(" [ dim-list ] ")" ] [ "As" type-name ] ;
                                                              (* an omitted "As" clause is the static error missing-type, §5.1 *)
dim-list       = dim-bound { "," dim-bound } ;
dim-bound      = expression [ "To" expression ] ;
type-name      = "Byte" | "Integer" | "Long" | "Single" | "Double" | "Boolean" | "String"
               | IDENT ;                                      (* Character, Resource, a host interface or a record type *)
const-stmt     = "Const" const-item { "," const-item } ;
const-item     = IDENT [ "As" type-name ] "=" expression ;
```

### 15.3 Statements

```
body           = { body-line } ;
body-line      = NL | LABEL NL | statement-list NL | block-stmt ;
statement-list = simple-stmt { ":" simple-stmt } [ ":" ] | single-if ;   (* a trailing ":" is allowed (VB6); a leading ":" or "::" is unexpected-token *)
inline-list    = simple-stmt { ":" simple-stmt } ;
single-if      = [ inline-list ":" ] "If" expression "Then" inline-list [ "Else" inline-list ] ;

simple-stmt    = "Dim" var-decl { "," var-decl }
               | "Static" var-decl { "," var-decl }
               | const-stmt
               | "ReDim" [ "Preserve" ] redim-item { "," redim-item }
               | "Erase" designator { "," designator }
               | [ "Let" ] designator "=" expression
               | "Set" designator "=" expression
               | "Call" designator
               | designator [ call-args ]
               | "Exit" ( "Do" | "For" | "Sub" | "Function" )
               | "On" "Error" ( "GoTo" ( IDENT | "0" ) | "Resume" "Next" )
               | "Resume" ( "Next" | IDENT )                  (* "Resume" alone and "Resume 0": not-supported, §12.2 *)
               | "RaiseEvent" IDENT [ "(" [ arg-list ] ")" ]
               | "Sleep" expression
               | "Wait" "For" IDENT "." member-name [ "(" IDENT { "," IDENT } ")" ]
               | "Unload" expression
               | "DoEvents"
               | "End" ;
redim-item     = IDENT "(" dim-list ")" [ "As" type-name ] ;  (* As must repeat the declared element type (type-mismatch) *)
call-args      = arg-list ;                                   (* see §15.5 rule 2 *)
arg-list       = argument { "," argument } ;
argument       = [ IDENT ":=" ] expression ;

block-stmt     = if-block | select-block | for-block | do-block | while-block | with-block | parallel-block ;
if-block       = "If" expression "Then" NL body
                 { "ElseIf" expression "Then" NL body }
                 [ "Else" NL body ]
                 "End" "If" NL ;
select-block   = "Select" "Case" expression NL { NL }
                 { "Case" case-item { "," case-item } NL body }
                 [ "Case" "Else" NL body ]
                 "End" "Select" NL ;
case-item      = "Is" case-op expression | expression [ "To" expression ] ;
case-op        = "=" | "<>" | "<" | ">" | "<=" | ">=" ;
for-block      = "For" IDENT "=" expression "To" expression [ "Step" expression ] NL body "Next" [ IDENT ] NL ;
do-block       = "Do" [ ( "While" | "Until" ) expression ] NL body "Loop" [ ( "While" | "Until" ) expression ] NL ;
while-block    = "While" expression NL body "Wend" NL ;
with-block     = "With" expression NL body "End" "With" NL ;
parallel-block = "Parallel" [ "Any" ] NL { NL } branch branch { branch } "End" "Parallel" NL ;
branch         = "Branch" NL body ;
```

### 15.4 Expressions

```
expression     = imp-expr ;
imp-expr       = eqv-expr { "Imp" eqv-expr } ;
eqv-expr       = xor-expr { "Eqv" xor-expr } ;
xor-expr       = or-expr  { "Xor" or-expr } ;
or-expr        = and-expr { "Or" and-expr } ;
and-expr       = not-expr { "And" not-expr } ;
not-expr       = "Not" not-expr | cmp-expr ;
cmp-expr       = cat-expr { compare-op cat-expr } ;
compare-op     = "=" | "<>" | "<" | ">" | "<=" | ">=" | "Is" ;
cat-expr       = add-expr { "&" add-expr } ;
add-expr       = mod-expr { ( "+" | "-" ) mod-expr } ;
mod-expr       = idiv-expr { "Mod" idiv-expr } ;
idiv-expr      = mul-expr { "\" mul-expr } ;
mul-expr       = neg-expr { ( "*" | "/" ) neg-expr } ;
neg-expr       = "-" neg-expr | pow-expr ;
pow-expr       = primary { "^" pow-operand } ;
pow-operand    = "-" pow-operand | primary ;
primary        = designator | literal | "(" expression ")" ;
designator     = ( IDENT | STRFUNC | "." member-name ) { "." member-name | "(" [ arg-list ] ")" } ;
member-name    = IDENT | keyword ;
literal        = INTEGER | FLOAT | STRING | "True" | "False" | "Nothing" ;
```

### 15.5 Resolved ambiguities

1. **Assignment or call.** A statement that starts with a designator is an assignment if the designator is followed by `=`, otherwise a
   call. In expressions `=` is always comparison.
2. **Call statement without `Call`.** The callee is the designator **without** a final parenthesized group; the tokens after it, up to
   the end of the statement, are the arguments. So `Owl.Speak ("Hi") & "!"` has one argument, `("Hi") & "!"`, and `Swap (X), Y` has
   two, the first parenthesized (§7.4). If the arguments are exactly one parenthesized group with two or more items (`Greet("Ada", 3)`)
   the statement is `call-parentheses`; `Name()` means no arguments. With `Call`, the final parenthesized group is the argument list,
   and an argument written `(x)` inside it is parenthesized.
3. **Parentheses after a name** in an expression are a call, an array index, or the index of an array field; the binder decides from
   the declaration. A function with no parameters may be called without parentheses (`x = Rnd`).
4. **Parenthesized argument.** An argument whose whole text is `( expression )` is a parenthesized expression and passes a temporary
   (§7.4); `Swap X, (Y)` and `Call Swap(X, (Y))` agree.
5. **Labels.** `IDENT :` as the only content of a line is a label; anywhere else `:` separates statements (`label-not-alone` if a
   statement follows a label).
6. **Single-line `If`.** `Then` followed by anything but `NL` makes a single-line `If`; its `Else` belongs to it. A single-line `If`
   cannot contain another `If` (`nested-single-line-if`) and must be the last statement of its line.
7. **`End`** followed by `If`, `Select`, `Sub`, `Function`, `With`, `Type` or `Parallel` closes a block; `End` alone is the statement.
8. **`Case Else`** is the else clause; `Case Is` starts a comparison item, whose operator is one of `=`, `<>`, `<`, `>`, `<=`, `>=`
   (`Case Is Is x` is `unexpected-token`).
9. **Keywords after `.`** are member and field names (`Owl.Stop`, `Owl.Wait`, `.Play`).
10. **`Wait`** at the start of a statement must be followed by `For`; `Wait` as a member is never a statement keyword.
11. **Unary minus and `^`.** `-2 ^ 2` = −(2²); `2 ^ -1` = 2^(−1); `2 ^ 3 ^ 2` = (2³)² (left-associative, VB6).
12. **`Not` and comparison.** `Not a = b` is `Not (a = b)` (precedence table).
13. **Leading `.`** is valid only inside `With` (`with-required`).
14. **`ReDim` target.** `ReDim` never declares: its designator must name a declared dynamic array (`unknown-name`, `redim-fixed`).
15. **Array parameter.** `Name() As T` in a parameter list declares an array parameter; `Name` alone a scalar, object or record.

## 16. Canonical tree, diagnostics and tooling

### 16.1 Canonical form

* **Syntax tree.** A concrete tree with every token, comment, blank line and continuation (trivia) so that tools can edit source
  without reformatting it. The canonical JSON form (for conformance, CF §13.2) omits trivia and uses CF §3 conventions (sorted keys,
  integer numbers; floating literals are written as their source text). Its exact schema (node kinds, member names, the order of
  children) is given in §16.5.
* **Case.** Keywords are recorded in the canonical spelling of §4.3; names keep the spelling of their declaration and every reference
  records the declaration it binds to. A formatter rewrites references to the declared spelling and keywords to canonical spelling
  (the VB6 IDE's behaviour).
* **Node kinds**: one kind per production of §15 (`SubProcedure`, `IfBlock`, `CallStatement`, `MemberAccess`, `BinaryExpression`,
  `ReDimStatement`, `TypeDeclaration`, …). Every node has a source span: start and end line and column and start and end offset, as
  defined in §4.1 (lines and columns 1-based, columns and offsets in UTF-16 code units, offsets 0-based, the end exclusive).
* **Statement ids.** Breakpoints, script events and errors refer to statements by a stable integer id. Ids are numbered from **0**
  over the whole script: the procedures in document order and, within each procedure, its nodes in **pre-order** (a node before its
  children, children in source order). Every simple statement receives an id — including `Dim`, `Static` and `Const` inside a
  procedure and the statements inside a single-line `If` (after the `If` itself) — as does every block statement (`If`, `Select`,
  `For`, `Do`, `While`, `With`, `Parallel`) and every clause `ElseIf`, `Else`, `Case`, `Case Else` and `Branch`. Labels, procedures
  and their parameters, module-level declarations (`Option Explicit`, `Const`, `Dim`, `Event`, `Type`) and invalid lines
  (`InvalidStatement`) receive none. The kinds that carry ids are listed in §16.5.
* **Binding.** The bound tree adds to each name its symbol (module variable, local, parameter with its passing mode, constant,
  procedure, built-in, field, member of `Character`/`Resource`/an interface), to each expression its type and to each conversion an
  explicit node, and to each literal its typed value (the exact bits for Single and Double).

### 16.2 Tooling support (anticipated, not specified as an IDE)

| Need | Provided by |
|---|---|
| Highlighting | the lexer's token kinds (keyword, type name, identifier, member, literal kinds, operator, comment, label) |
| Completion, navigation, signatures | the semantic model (§16.7): the binder's symbols and resolutions, record fields, the member lists of `Character`, `Resource` and interfaces, and the built-in names |
| Formatting | concrete tree plus the canonical spelling rules; VB6 indentation conventions |
| Source-preserving edits | concrete tree with trivia and spans |
| Breakpoints | statement ids; a breakpoint suspends the instance before the statement (event `script-paused`, §16.4); logical time does not advance while suspended (§9.3). `Dim`, `Static` and `Const` statements inside procedures have ids (§16.1) but are not executed: breakpoints and steps never stop there |
| Pause | `suspend` requests a pause that takes effect at the next suspension point (§16.6); `cancelSuspend` withdraws it while it is pending |
| Step Into / Over / Out | a completed step suspends the instance again (`script-paused` with reason `step`); execution frames: Into enters a called procedure; Over runs a call to completion; Out runs to the caller. Inside `Parallel`, stepping follows the selected branch; other branches run only at their blocking points |
| Variables and call stack | each execution context (the implicit branch of an execution, or a `Branch`, §16.6) has its own call stack; each frame lists parameters, the function result, locals and `Static` locals, classified; records expand; arrays give their dimensions and element count and are read in pages; module variables per instance (§16.6) |

### 16.3 Diagnostics

A diagnostic has a `code` (normative, kebab-case), a `category` (`parse`, `static`, `resolve`, `runtime`, `host`), a `severity`
(`error`, `warning`), a source span, the statement id when it concerns execution, optional related spans and a non-normative message.
After a parse error the rest of the logical line is skipped, so a logical line has at most one parse diagnostic; parsing resumes at the next logical line. A block-closing keyword that does not match the innermost open block is `block-mismatch` and closes that block. After `invalid-encoding`, `document-too-large` or `unsupported-version` there is no tree;
after any other parse error (including `missing-version`) parsing continues and the tree contains `InvalidStatement` nodes. Diagnostics
are sorted by line, then column, then code (ordinal); a repeated pair (code, start offset) is reported once; at most 100 are kept. A
script with any error cannot run, and validating a tree with parse errors returns only its parse diagnostics. The position of a
diagnostic is the start of its span (§4.1); conformance compares codes, severities and start positions only (CF §13).

| Category | Codes |
|---|---|
| parse | `invalid-encoding`, `invalid-character`, `line-too-long`, `unterminated-string`, `invalid-number`, `type-suffix`, `unexpected-token`, `missing-version`, `unsupported-version`, `reserved-word`, `not-supported`, `label-not-alone`, `call-parentheses`, `nested-single-line-if`, `block-mismatch`, `document-too-large`, `nesting-too-deep`, `expression-too-complex` |
| static | `missing-type`, `duplicate-declaration`, `shadowed-name`, `unknown-name`, `unknown-member`, `unknown-type`, `type-mismatch`, `byref-type-mismatch`, `array-byval`, `record-byval`, `array-fixed`, `redim-fixed`, `index-count`, `recursive-type`, `set-required`, `set-not-allowed`, `read-only`, `loop-variable-assigned`, `invalid-exit`, `invalid-entry`, `unknown-label`, `missing-argument`, `unknown-argument`, `duplicate-argument`, `too-many-arguments`, `dynamic-name`, `with-required`, `handler-signature`, `event-observed-twice`, `character-conflict`, `branch-assignment`, `invalid-in-branch`, `invalid-doevents`, `constant-required`, `constant-error`, `limit-exceeded`; warnings `unreachable-code`, `unused-variable`, `unchecked-member`, `state-preempted` |
| resolve | `character-unresolved`, `character-invalid`, `unknown-animation`, `unavailable-animation`, `unknown-state`, `state-unusable`, `resource-unresolved`, `resource-type`, `host-object-missing`, `interface-mismatch`, `unknown-interface`; warning `unchecked-name` |
| runtime | `instance-busy`, `instance-ended`, `unknown-entry`, `argument-missing`, `argument-unknown`, `argument-type`, `limit-exceeded` (an instance whose module storage exceeds the host's limits, §17.1); plus every run-time error as `error-<number>` |
| host | `host-call-failed`, `interface-invalid` (an interface description that is not valid, for example a `ByRef` parameter) |

**Positions.** A diagnostic starts at the smallest construct at fault: the declared name, the right-hand side of an assignment, the
start of a binary expression, the argument, the parameter (including a `ByVal` keyword), the member-name token. Exceptions:

| Code | Position |
|---|---|
| `set-required`, `set-not-allowed`, `array-fixed` | the statement |
| `call-parentheses` | the `(` |
| `not-supported` | the unsupported keyword (`Variant`, the `Public` of `Public Type`, …) |
| `handler-signature` | the procedure name |
| `loop-variable-assigned` | the assignment target (`i = 5` at `i`), or the argument passed `ByRef` |
| `read-only` | the member-name token (the default rule); for a bare name (a constant, `Pi`), that name |
| `branch-assignment`, `character-conflict`, `event-observed-twice` | the `Parallel` keyword of the block, with related spans at the conflicting uses |
| `event-observed-twice` outside `Parallel` (a `Wait For` of an event that a handler also observes) | the `Wait For` statement |
| `invalid-entry` | the first token of the procedure header (`Public`) |
| `missing-argument` | the start of the call (the callee); independent of `unknown-argument` and `duplicate-argument`, which are at the argument |
| `with-required` | the `.` of the member access |
| `invalid-exit`, `state-preempted` | the statement (the `Exit` statement, the `PlayState` statement) |
| `invalid-doevents`, `invalid-in-branch` | the call site |
| `limit-exceeded` | dimensions, elements and storage cells of a declared variable: its declared name; parameters of a procedure: the first token of its header; parameters of an `Event`: the 17th parameter; record types, procedures, module variables, fields per record: the name of the first one over the limit; statements: the first statement over the limit; branches: the ninth `Branch`; host call arguments: the 17th argument |
| `recursive-type` | each field in the cycle, at the field (one diagnostic per field) |
| a record over the cell limit (§17.1) | the type name, and each oversize field |
| `invalid-encoding` | the first invalid byte |
| `line-too-long` | column 1 of the line |
| `type-suffix` | the suffix character |
| `unsupported-version` | the version number |

**Parser resolutions.**

| Construct | Code |
|---|---|
| `Optional` without a default, a default without `Optional`, a required parameter after an `Optional` one (§7.3), a positional argument after a named one | `unexpected-token` |
| module-level `Public x` or `Private x` (variables: use `Dim`); `Public Type`; `Option Base`, `Option Compare`, `Option Private` | `not-supported` |
| module-level `Static` or executable statement (§3.1); `Dim WithEvents` inside a procedure (§5.1) | `unexpected-token` |
| `Parallel` with fewer than 2 branches; with more than 8 | `unexpected-token`; static `limit-exceeded` |
| a `Next` variable that differs from the `For` variable; `Else`/`ElseIf` after `Else`; `Case` after `Case Else`; `End …` not alone on its line | `block-mismatch` |
| `Rnd(n)` (§11.5), `Like` | `not-supported` |
| a block nested too deeply (§17) | `nesting-too-deep`; the whole block becomes one `InvalidStatement` |

**Binder resolutions.**

| Subject | Rule |
|---|---|
| Scope | one scope per procedure: a local may be used before its `Dim` line (VB6, no block scope, §5.1) |
| Constants | fixed array bounds with upper < lower, and cycles between constants, are `constant-error` |
| `HostObject` | allowed only as `Set x = HostObject("name")`, whose interface type is the type of `x` (`type-mismatch` elsewhere); one name used with two interfaces is `type-mismatch`. A `HostCharacter` name the environment does not bind is `host-object-missing` |
| Host members | type names are classified by §5.1: with interface descriptions listed (possibly none), an undescribed host interface type is `unknown-type`; a host object binding whose interface is not described is `unknown-interface`. When the environment lists no interface descriptions, host member uses are the warning `unchecked-member`: validation can succeed with warnings, but such a program cannot be instantiated without the interfaces — `createInstance` always has the bound interfaces and validates again with them (§10.1) |
| Handlers (§9.5) | a procedure `var_Event` is a handler when `var` is the **longest** `WithEvents` variable name that prefixes it followed by `_`; a name matching no `WithEvents` variable is an ordinary procedure. An unknown event is `unknown-member`; a `Public` handler, a `Function` handler, a parameter that is not `ByVal`, or parameter types that differ from the event's are `handler-signature` |
| Labels | allowed only at the top level of a procedure body or of a `Branch` body; a reference to a label elsewhere is `unknown-label` |
| Branches | `Exit` that would leave a `Branch` is `invalid-exit`; `DoEvents` or `End` inside a branch is `invalid-in-branch`; `DoEvents` reachable from a handler is `invalid-doevents` at the call site; `Parallel` nesting depth is checked lexically only; `character-conflict` counts the characters a branch uses through the procedures it calls |
| `For` | the variable must be a local, or a `ByVal` parameter, of a numeric type (`type-mismatch`) |
| `Wait For` | on a variable not declared `WithEvents`: `type-mismatch`; more captures than event parameters: `too-many-arguments`; fewer: `missing-argument` |
| `With` | on a record value that is not assignable: `type-mismatch` |
| Functions | inside a `Function`, its bare name is the result variable and `F(args)` a recursive call (VB6); the result type follows the rule of variable types (§5.1) |
| Arguments | a call reports `missing-argument` independently of `unknown-argument` and `duplicate-argument` (all that apply) |
| Array dimensions | a `Dim` with more than 8 dimensions is static `limit-exceeded`; a `ReDim` with more than 8 is run-time error 9 (§5.2), not a static error |
| Animation and state names (resolve) | `unknown-animation` only when the literal name is missing from **every** character the variable can hold, tracked from its `Set` sources flow-insensitively; a variable that can hold a parameter, a host-bound character or a `ByRef`-passed variable is unknown and not checked; a computed name is the warning `unchecked-name` when the environment lists characters; `unavailable-animation` and `state-unusable` are reported from the environment's optional lists |
| `unreachable-code` | once, at the first statement after `Exit`, `End` or `Resume`, covering the statements up to the next label |
| `unused-variable` | for module variables, locals and `Static` locals that are never referenced |
| `state-preempted` (§9.1 case 6) | the scan after a `PlayState` skips assignments without calls, `Set`, property writes, `RaiseEvent` and `DismissBalloon`, and stops at any other statement |

**Follow-on diagnostics.** A declaration with `missing-type` does not also give `unused-variable`. `Public Type` is parsed as a type
declaration and reported once, as `not-supported` at the `Public` keyword, with no follow-on diagnostics (§5.3). Members of a host-bound character are not checked against a character, and members of a host
object without an interface description are not checked.

Resource validation with an environment checks literal animation and state names against the characters (warning `unchecked-name`
when a name is computed). A script validated without characters is reported as "resources not checked", never as valid.

### 16.4 Script events

An instance reports these events to the host, each at the logical time T at which it happens (§9.3). Their canonical form for
conformance is CF §13.5.

| Event | Members |
|---|---|
| `script-started` | `execution`, `entry` (the entry point, or the handler procedure, in its declared spelling), `arguments` — reported in the `settle` round in which the execution runs, immediately before its first statement (§9.3). Executions are numbered 1, 2, … per script host in the order they are created: an entry by `instance.run`, a handler run when `settle` starts it (§9.5) |
| `script-statement` | `execution`, `statement`, `branch` — only when the host enables tracing (editors highlight the running statement) |
| `script-submitted` | `execution`, `statement`, `agent`, `request` |
| `script-request-ended` | `execution`, `agent`, `request`, `status` (`completed`, `cancelled`, `failed`), `code` (the failure code or none) — for every request the script submitted, when the script host observes it terminal |
| `script-host-call` | `execution`, `statement`, `call` (host calls of the script host numbered 1, 2, … in call order), `object` (the binding name), `member`, `arguments`; then `script-host-result` with `call` and either `result` (`null` for a `sub`) or `error` with the error's `number` (CF §13.5: `{"number": n}`) when the call completes or fails |
| `script-raised` | `execution`, `event`, `arguments` (`RaiseEvent`) |
| `script-event-queued`, `script-event-dropped` | `event`, `source`, `arguments` |
| `script-event-taken` | `event`, `source`, `arguments`, `execution` (the taking execution), `by` (`handler` or `wait-for`), and for `wait-for` the `statement` of the `Wait For` |
| `script-event-removed` | `event`, `source`, `arguments`, `by` (`rebinding` or `end`) |
| `script-error` | `execution`, `branch`, `statement` (§12.2: the innermost statement; none for a frame that could not be allocated), `number`, `source` (`Err.Source`), `handled`, `callStack` |
| `script-paused` | `execution`, `branch` (the branch path of the suspended execution context, §16.6), `statement` (the statement it is suspended before), `reason` (`breakpoint`, `step` or `pause`, §16.6), `callStack` — when the debugger suspends the instance (§16.2), all captured at the suspension point; resumption has no event of its own and shows in the events that follow |
| `script-ended` | `execution`, `status`, `error` |

`event` is the event name in its declared spelling; `source` of an event is the object that raised it (the character or the host
object). These events, with the runtime's events (RT §18), form the conformance trace of a script run, in the order of §9.3.

### 16.5 Canonical tree schema

The canonical tree is a value of CF §3.1, serialized by CF §3.2 (sorted keys, no whitespace, integers only; strings escape `"`, `\`
and U+0000–U+001F only). It is produced only when parsing returns a tree (§3.1, §16.3); a tree with parse errors contains
`InvalidStatement` nodes where lines could not be parsed.

**Every node** is an object with:

| Key | Value |
|---|---|
| `kind` | the node kind (table below) |
| `line`, `column` | the position (§4.1: 1-based, columns in UTF-16 code units) of the node's first token |
| `id` | present only on the kinds marked *id* below: the statement id (§16.1), or `null` for such a node outside procedures (a module-level `Const` or `Dim`) |
| the members of its kind | below |

Trivia (comments, whitespace, line ends, continuations) and punctuation (parentheses of lists, commas, `:`, `As`, `To`, `=` of
declarations) are not represented. An absent optional part is `null`; a list that can be empty is `[]` when empty. Names (identifiers,
labels, member and field names, event names, `Wait For` captures) are written **as in the source**. Keywords are written in the
canonical spelling of §4.3; this applies to type names that are keywords (`Integer`, `String`, …), access and passing keywords,
`Exit` targets, word operators and the keyword `String` used as a function name; a type name that is an identifier (`Character`, a
record or interface name) is written as in the source. Named arguments keep their source order.

*Module and declarations*

| Kind | Members |
|---|---|
| `Script` | `version` (a `VersionDirective`, or `null` after `missing-version`), `members` (the module-level nodes in source order: declarations, procedures, `InvalidStatement`) |
| `VersionDirective` | `major`, `minor` (integers, §3.1) |
| `OptionExplicitStatement` | — |
| `ConstStatement` *id* | `constants`: list of `Constant` |
| `Constant` | `name`, `type` (type name or `null` when missing), `value` (expression) |
| `DimStatement` *id* | `withEvents` (boolean), `variables`: list of `Variable` |
| `StaticStatement` *id* | `variables`: list of `Variable` |
| `Variable`, `Field` | `name`, `bounds` (`null` for a scalar, `[]` for a dynamic array `()`, else a list of `ArrayBound`), `type` (type name or `null`) |
| `ArrayBound` | `lower` (expression, or `null` when only the upper bound is written), `upper` (expression) |
| `EventDeclaration` | `name`, `parameters`: list of `Parameter` |
| `TypeDeclaration` | `private` (boolean: `Private` written), `name`, `fields`: list of `Field` |
| `SubProcedure` | `access` (`"Public"`, `"Private"` or `null`), `name`, `parameters`, `body` |
| `FunctionProcedure` | as `SubProcedure`, plus `returnType` (type name or `null`) |
| `Parameter` | `optional` (boolean), `passing` (`"ByVal"`, `"ByRef"` or `null` when not written), `name`, `array` (boolean: `()` written), `type`, `default` (expression or `null`) |

A `body` is the list of statements and `Label` nodes in source order.

*Statements* (all *id* except `Label` and `InvalidStatement`)

| Kind | Members |
|---|---|
| `ReDimStatement` | `preserve` (boolean), `items`: list of `ReDimItem` {`target` (expression), `bounds` (list of `ArrayBound`), `type` (type name or `null`)} |
| `EraseStatement` | `targets`: list of expressions |
| `AssignmentStatement` | `let` (boolean: `Let` written), `target`, `value` (expressions) |
| `SetStatement` | `target`, `value` |
| `CallStatement` | `call` (boolean: `Call` written), `callee` (expression: the designator without its argument list, §15.5 rule 2), `arguments`: list of `Argument` {`name` (named argument, or `null`), `value`}. `F (x)` without `Call` has one argument whose value is a `ParenthesizedExpression`; `F` and `F()` have `[]` |
| `ExitStatement` | `target`: `"Sub"`, `"Function"`, `"Do"` or `"For"` |
| `OnErrorStatement` | `mode`: `"GoTo"` (`On Error GoTo label`), `"Disable"` (`On Error GoTo 0`) or `"ResumeNext"`; `label` (for `GoTo`, else `null`) |
| `ResumeStatement` | `label` (`null` for `Resume Next`) |
| `RaiseEventStatement` | `name`, `arguments` (list of `Argument`) |
| `SleepStatement` | `duration` (expression) |
| `WaitForStatement` | `object` (the variable name), `event`, `captures` (list of names) |
| `UnloadStatement` | `target` (expression) |
| `DoEventsStatement`, `EndStatement` | — |
| `Label` | `name` |
| `SingleLineIf` | `condition`, `then` (list of statements), `else` (list of statements, or `null` without `Else`) |
| `IfBlock` | `condition`, `body`, `elseIfs` (list of `ElseIfClause` *id* {`condition`, `body`}), `else` (`ElseClause` *id* {`body`} or `null`) |
| `SelectBlock` | `expression`, `cases` (list of `CaseClause` *id* {`items`, `body`}), `else` (`CaseElseClause` *id* {`body`} or `null`) |
| `CaseValue`, `CaseRange`, `CaseIs` | {`value`}; {`lower`, `upper`}; {`operator` (`"="`, `"<>"`, `"<"`, `">"`, `"<="`, `">="`), `value`} |
| `ForBlock` | `variable` (name), `start`, `end`, `step` (expression or `null`), `body`, `next` (the name after `Next`, or `null`) |
| `DoBlock` | `doCondition`, `body`, `loopCondition`: each a `LoopCondition` {`until` (boolean: `Until` rather than `While`), `condition`} or `null` |
| `WhileBlock` | `condition`, `body` |
| `WithBlock` | `expression`, `body` |
| `ParallelBlock` | `any` (boolean), `branches`: list of `BranchClause` *id* {`body`} |
| `InvalidStatement` | — (only in trees with parse errors; no id) |

*Expressions*

| Kind | Members |
|---|---|
| `LiteralExpression` | `type` and `value`: `"Integer"` or `"Long"` with the integer value (hexadecimal and octal literals: their Long value, §4.2); `"Double"` with the literal's **source text** as a string (`"1.5E-3"`, `"2."`, `"3000000000"`: a decimal integer literal above 2,147,483,647 is a Double); `"String"` with the string's content (`""` already reduced to `"`); `"Boolean"` with `true` or `false`; `"Nothing"` with `null` |
| `NameExpression` | `name`: as written, including a written `$` (`Left$`, `left`, `String$`); a keyword in a name position (the type keyword `String` without `$`) is in canonical spelling |
| `MemberAccess` | `target` (expression, or `null` for `.member` inside `With`), `member` |
| `InvocationExpression` | `target`, `arguments` (list of `Argument`): a call, an array index or a field index (§15.5 rule 3) |
| `UnaryExpression` | `operator` (`"-"` or `"Not"`), `operand` |
| `BinaryExpression` | `operator`, `left`, `right`. Symbol operators as written (`+ - * / \ ^ & = <> < > <= >=`); word operators in canonical spelling (`Mod`, `And`, `Or`, `Xor`, `Eqv`, `Imp`, `Is`) |
| `ParenthesizedExpression` | `expression` |

The tree records the source structure only: precedence is visible in the nesting of `BinaryExpression` and `UnaryExpression` (§6.7),
and no conversion, binding or constant folding is represented.

### 16.6 Debugger and inspection

This section states what every SDK's debugger and inspection operations (§10.1) observe and guarantee. The operation names are
language-neutral: each SDK names and represents them in its own idiom; the capabilities and their meaning are the same. The debugger
adds no syntax and changes no rule of execution: a program behaves identically with and without it, except that a suspension stops
the instance (§9.3 *Paused execution*).

**Suspension points.** The debugger suspends an instance only before a statement or clause that has an id (§16.1), when an execution
context (below) reaches it; `Dim`, `Static` and `Const` statements inside procedures are not suspension points. A context waiting at a
blocking point (§9.2) reaches no suspension point until it resumes: a suspension never interrupts a statement, a request submission, a
host call or a runtime advance. Nothing of a suspended instance runs while it is suspended. In particular, when a suspension occurs
while a `Parallel` statement is starting its branches (§9.4 *Creation*), the remaining branches are started after the instance is
resumed, immediately after the branch that was being started has reached its next blocking point or finished, exactly as they would
have been started without the suspension, and before any other context runs. *Correction:* earlier SDKs started the remaining
branches while the instance was suspended.

**Reasons.** At a suspension point the instance suspends when (a) the statement id is a breakpoint (`breakpoint`); (b) an active step
completes there (`step`, §16.2); (c) a pause is pending (`pause`). When several hold at the same point the reason is the first of
`breakpoint`, `step`, `pause`, whatever order an implementation tests them in. Every suspension ends the active step and satisfies (clears)
a pending pause, whatever its reason. The suspension is reported by `script-paused` (§16.4) with the reason, the execution and
branch path of the suspended context, the statement and the call stack, all captured at the suspension point. *Correction:* earlier
SDKs reported an explicit pause with reason `step`.

**Pause requests.**

| Operation | Rule |
|---|---|
| `suspend()` | when the instance is not suspended, a pause becomes pending (requesting it again changes nothing); when it is suspended, nothing happens: no pause becomes pending, so resuming does not suspend again at once. *Correction:* earlier SDKs left such a request pending |
| `cancelSuspend()` | withdraws a pending pause and returns true; returns false when no pause is pending. It changes nothing else: a suspended instance stays suspended, an active step keeps its target, and breakpoints, executions, requests, events and time are untouched |
| `suspendPending` | true while a pause is pending: requested, not yet taken effect and not withdrawn |

A pending pause belongs to the instance, not to an execution: it takes effect at the next suspension point any context of the instance
reaches, also in an execution started later (an entry the host runs, a handler). It stays pending while every context waits (logical time
advances as usual until it takes effect) and when the execution that was running completes, fails or is cancelled; it is cleared by a
suspension (above), by `cancelSuspend`, by `End` and by disposal. Requesting or withdrawing a pause never moves time, runs statements or
changes request ownership.

**Execution contexts.** An *execution context* is one cooperative thread of an execution (§3.3, §9.4): the implicit branch of an
execution, or one `Branch` of a running `Parallel`. Its identity is the pair (execution number, branch path); the branch path is the list
of statement ids of the enclosing `Branch` clauses, outermost first (`[]` for the implicit branch), the `branch` of `script-statement`,
`script-error` and `script-paused`. No two contexts of an instance have the same identity at the same time (a context runs at most one
`Parallel` at a time, and the branches of one `Parallel` have different ids).

`contexts()` returns the contexts of an instance in this order: the executions that have not finished, in start order (§10.1); within an
execution its implicit branch, then the branches of its running `Parallel` in source order, each immediately followed by its own nested
contexts (pre-order, depth first). Each context has:

| Member | Meaning |
|---|---|
| `execution`, `branch` | the identity |
| `kind` | `execution` (the implicit branch of an entry), `handler` (the implicit branch of a handler execution, §9.5) or `branch` |
| `parent` | for a branch, the branch path of the context that runs its `Parallel` (in the same execution); none for an implicit branch |
| `parallel` | for a branch: the statement id of its `Parallel`, whether it is `Parallel Any`, and its position (1 for the first `Branch`) |
| `state` | `not-started`, `running`, `runnable`, `waiting`, `suspended`, `completed`, `failed` or `cancelled` (below) |
| `wait` | for a `runnable` or `waiting` context, its blocking point: `request` (a request method), `host-call` (a host member call), `sleep`, `event` (`Wait For`), `branches` (`End Parallel`), `handlers` (`DoEvents`) or `budget` (stopped by the per-advance budget, §9.3 *Partial advance*); none otherwise |
| `until` | for `wait` = `sleep`, its deadline |
| `procedure`, `statement` | the procedure (declared spelling) and the current statement of the context's innermost frame; none when the context has no frame (not started or finished) |
| `suspension` | true for the context the instance is suspended in |
| `callStack` | the call stack as in `script-error` (§16.4): innermost first, continuing through the frames of the enclosing contexts |

| State | Meaning |
|---|---|
| `not-started` | created and not yet run: an execution before its first `settle`, or a branch its `Parallel` has not started yet (the per-advance budget stopped the block) |
| `running` | executing a statement; observable only from a host callback during `settle` |
| `runnable` | at a blocking point whose condition is satisfied, or stopped by the per-advance budget: it continues in the next `settle` |
| `waiting` | at a blocking point whose condition is not satisfied |
| `suspended` | the context the debugger suspended |
| `completed`, `failed`, `cancelled` | a finished branch of a `Parallel` that is still executing; a losing `Parallel Any` branch is `cancelled` |

A finished branch stays listed only while the context that runs its `Parallel` is still executing that statement; it disappears when
that context leaves the statement. A finished execution has no contexts. Nothing else is retained, so completed history is not
inspectable. The contexts, their order and every member depend only on the program, its inputs and the timeline (§9.8).

**Frames and variables.** `frames(context)` returns the frames of a live context, innermost first, continuing through the frames of the
enclosing contexts (a branch shares the frame of the procedure that contains its `Parallel` with the context that runs it); no frames for a
context that has not started, has finished or no longer exists. `frames(execution)` returns the frames of the suspended context when the
instance is suspended in that execution, else of the execution's implicit branch. Frames and variables can be read at any time between
two operations of the host, not only while the instance is suspended; values are those at the moment of the call.

A frame has its procedure, its current statement and its variables: the parameters in declaration order, the function result (of a
`Function`), the local variables in declaration order and the procedure's `Static` locals in declaration order. `moduleVariables()`
returns the module variables in declaration order. A variable has:

| Member | Meaning |
|---|---|
| `name` | the declared spelling (the result has the function's name) |
| `type` | the type name: a scalar type keyword, `Character`, `Resource`, a record or interface name, or `T()` for an array of `T` |
| `category` | `parameter`, `result`, `local`, `static`, `module`; `field` and `element` inside records and arrays |
| `passing` | for a parameter: `ByVal`, `ByRef` or `array` (an array parameter, always a reference, §5.2); none otherwise |
| `withEvents` | true for a module variable declared `WithEvents` |
| declaration | the position (§4.1) of the declared name; none for elements |
| value | below |

Constants are not storage and are not variables; their values come from the semantic model (§16.7). A `ByRef` parameter shows the value
of the location it refers to and remains a parameter. Each frame of a recursive procedure shows its own invocation's parameters and
locals; the procedure's `Static` locals are the same storage in all its frames.

A value is: a scalar's typed value; for an object variable, `Nothing` or the object (a character, a resource by its id, a host object by
its binding name); for a record, its fields as variables in declaration order; for an array, its **array metadata** without elements:

| Member | Meaning |
|---|---|
| `elementType` | the element type name |
| `allocated` | the array has storage (a dynamic array before `ReDim` or after `Erase` has none) |
| `fixed` | a fixed-size array (§5.2); for an array parameter, the fixedness of the array it refers to |
| `rank` | the number of dimensions; 0 without storage |
| `bounds` | the lower and upper bound of each dimension; none without storage |
| `count` | the number of elements, the product of the dimension lengths; 0 without storage |

`elements(array, start, count)` returns at most `count` elements of an inspected array, from the 0-based position `start`, in
index-tuple order with the last index varying fastest (`(1, 1)`, `(1, 2)`, …, `(2, 1)`). Each element is a variable named by its index
tuple (`(3)`, `(1, 2)`) with category `element`. A `start` at or after the element count gives no elements; a negative `start` or `count`
is misuse; an SDK may return fewer than `count` elements, but never fewer than 1,000 when that many remain. Elements are read from the
array's storage at the time of the call (after a `ReDim` the pages follow the new shape). Arrays inside elements and fields again give
their metadata only. Inspection never materializes more elements than the requested page.

**Guarantees.** Inspection (`contexts`, `frames`, `moduleVariables`, `elements`, `suspendPending`) is read-only: it does not advance
logical time, run statements, evaluate expressions, call procedures or host members, draw random numbers, submit or cancel requests, take
or queue events, change the scheduling order, the step target or the suspension, or change the storage accounting (§17.1). Its results
are copies: they never give access to interpreter storage and never change afterwards. They describe the instance at the moment of the
call and are stale as soon as the instance runs again (an `advance`, `resume`, a step, a cancellation, a disposal). A run with any amount
of inspection between host operations produces the same trace, requests, values, random numbers and results as the same run without
it. Inspecting a disposed instance is misuse.

### 16.7 Semantic model

`analyze(tree, environment?)` returns the **semantic model** of a parsed tree: the symbols the binder declares and the resolutions it
makes (§16.1 *Binding*), for editors and other tools. It is computed by the same binder as `validate` with the same environment, without
running anything. The model is immutable and belongs to that tree, one source snapshot: it can be queried any number of times and from
any thread, and a changed text needs a new tree and a new model.

**Completeness.** The model of a tree without parse errors is *complete*. A tree with parse errors (§16.3) also has a model, but it is
incomplete: it contains only the declarations and resolutions of the lines that parsed (an `InvalidStatement` contributes nothing), and a
tool must not treat it as a valid program. Static errors never produce invented symbols: a rejected declaration (`duplicate-declaration`,
`shadowed-name`) is not a symbol, and a reference that does not resolve (`unknown-name`, `unknown-member`) has no symbol.

**Symbols.** `symbols()` lists the declared symbols in the order of their declared names in the text:

| Kind | Declared by | `container` |
|---|---|---|
| `sub`, `function` | procedures | none |
| `parameter` | parameters | the procedure |
| `local`, `static` | `Dim` and `Static` in a procedure | the procedure |
| `module-variable` | module-level `Dim` | none |
| `constant` | `Const` | the procedure, or none at module level |
| `record` | `Type` | none |
| `field` | the fields of a `Type` | the record |
| `event` | `Event` | none |
| `label` | labels | the procedure |

A symbol has `name` (declared spelling), `kind`, `type` (the type name as for variables in §16.6; for a `function` its result type; none
for `sub`, `event`, `label` and `record`), `container`, the position of its declared name (§4.1), and, where they apply: `access`
(`Public` or `Private` for procedures, `Private` when not written), `entry` (an entry point, §3.2), `handler` (the event a handler handles,
`variable.Event`, §9.5), `parameters` (of procedures and events: `name`, `type`, `passing` `ByVal`, `ByRef` or `array`, `optional` and
`default`, the typed default value), `value` (a constant's typed value; none when its evaluation failed), `withEvents`, and `bounds` (the
constant bounds of a fixed-size array).

**Built-in names and members.** `builtins()` lists the names of the language that are not declarations, the same for every script, in
this order and with these parameters (types: a scalar keyword, `numeric` for any numeric type, `scalar` for any scalar type, `array` for
any array; `[ ]` marks optional parameters, with their default when they have one):

| Kind | Names |
|---|---|
| `builtin-function` | `Len(s As String) As Long`; `Left$(s As String, n As Long) As String`; `Right$(s As String, n As Long) As String`; `Mid$(s As String, start As Long, [length As Long]) As String`; `InStr([start As Long = 1], s As String, find As String) As Long`; `InStrRev(s As String, find As String, [start As Long = -1]) As Long`; `UCase$(s As String) As String`; `LCase$(s As String) As String`; `Trim$(s As String) As String`; `LTrim$(s As String) As String`; `RTrim$(s As String) As String`; `Space$(n As Long) As String`; `String$(n As Long, c As scalar) As String`; `Replace(s As String, find As String, repl As String, [start As Long = 1], [count As Long = -1]) As String`; `Asc(s As String) As Long`; `Chr$(n As Long) As String`; `Str$(x As numeric) As String`; `Val(s As String) As Double`; `Hex$(n As Long) As String`; `Oct$(n As Long) As String`; `Abs(x As numeric) As numeric`; `Sgn(x As numeric) As Integer`; `Int(x As numeric) As numeric`; `Fix(x As numeric) As numeric`; `Round(x As numeric, [digits As Long = 0]) As numeric`; `Sqr(x As Double) As Double`; `Sin(x As Double) As Double`; `Cos(x As Double) As Double`; `Tan(x As Double) As Double`; `Atn(x As Double) As Double`; `Log(x As Double) As Double`; `Exp(x As Double) As Double`; `CByte(x As scalar) As Byte`; `CInt(x As scalar) As Integer`; `CLng(x As scalar) As Long`; `CSng(x As scalar) As Single`; `CDbl(x As scalar) As Double`; `CBool(x As scalar) As Boolean`; `CStr(x As scalar) As String`; `Rnd() As Single`; `LBound(a As array, [d As Long = 1]) As Long`; `UBound(a As array, [d As Long = 1]) As Long`; `LoadCharacter(id As String) As Character`; `HostCharacter(name As String) As Character`; `HostObject(name As String)` (its type is the type of the variable it is `Set` to, §10.2); `LoadResource(id As String) As Resource`; `LoadResString(id As String) As String` |
| `builtin-sub` | `Randomize([seed As Long])` |
| `builtin-constant` | `Pi As Double`; `vbCrLf As String`; `vbLf As String`; `vbTab As String` |
| `builtin-object` | `Err` (members below) |
| `builtin-type` | `Byte`, `Integer`, `Long`, `Single`, `Double`, `Boolean`, `String`, `Character`, `Resource` |

`members(type)` lists the members of a type: the fields of a record (kind `field`); the members of `Character` in the order of §8.3 and of
`Resource` (§10.3); the members and then the events of a described interface (§10.2), in the order of its description; and for `Err`
(§12.2) the read-only properties `Number As Long`, `Description As String`, `Source As String` and the methods `Clear()` and
`Raise(number As Long, [source As String], [description As String])`. A member has the symbol members above with kind `method` (no value),
`function` (a host function), `property`, `event` or `field`, its `container` (the type name), `type` (a property's, function's or
field's value type), `parameters`, `writable` (properties) and `request` (character request methods, §8.3). `Character` has the events
`Click` and `DoubleClick` (§8.3). An undescribed interface has no member list (none, not an empty list).

**Queries.** Positions are source positions of §4.1 (UTF-16 offsets, or lines and columns; LF and CR LF end lines, and a
supplementary character counts two code units). Names are compared ignoring case.

| Query | Result |
|---|---|
| `scopeAt(p)` | the procedure whose declaration, from its first token to the end of its `End Sub` or `End Function` line, contains p; else the module |
| `visibleAt(p)` | the declared symbols a name at p can denote (no block scope, §5.1): in a procedure, its parameters, local variables, `Static` locals, constants and labels, then the module's procedures, variables, constants, records and events; at module level the module's symbols only; each group in the order of `symbols()`. Fields are reached through `members`, built-in names through `builtins()` |
| `symbolAt(p)` | the symbol the identifier at p declares or refers to — a declared name, a name in an expression or a statement (a `For` variable, a `Wait For` variable or capture, a `RaiseEvent` event, a label after `GoTo` or `Resume`), a record field or a member after `.`, or a built-in name — or none when it is not resolved. The identifier at p is the identifier token whose span contains p (start ≤ p < end), else the one that ends at p |
| `signatureAt(p)` | when p is inside the argument list of a call of a procedure, a built-in, a member or a `RaiseEvent`: the callee and the 0-based index of the argument p is in (the number of separating commas of that list before p); none elsewhere |
| `members(type)` | as above |

Animation, state and resource names are not language symbols: they depend on the characters and packages a host binds, and editors
complete them from those bindings, outside this model.

## 17. Security and limits

A script is untrusted input. Its only effects are requests on characters it loaded or the host bound, events to the host, and calls of
members of interfaces the host registered. It cannot name files, URLs, processes, memory, ports, native libraries or COM objects;
resource and character ids are opaque and resolved by the host or the pack; references are interpreter storage locations, never
addresses. Implementations must not use `eval`, run-time code generation or reflection to execute scripts, and must check every limit
below.

| Limit | Default | Outcome |
|---|---|---|
| Script size | 1 MiB | `document-too-large` |
| Physical line | 1,000 bytes | `line-too-long` |
| Block nesting | 32 (`Parallel` 4) | `nesting-too-deep` |
| Expression depth / nodes | 32 / 256: the depth is the nesting depth of expression nodes of the canonical tree (§16.5) — each `BinaryExpression`, `UnaryExpression`, `ParenthesizedExpression`, `InvocationExpression` and `MemberAccess` adds one level, so a left-associative chain counts each operator; the nodes are the expression nodes of one expression | `expression-too-complex` |
| Statements in a script; procedures; module variables; record types; fields per record | 10,000; 500; 1,000; 100; 64 | `limit-exceeded` |
| Parameters per procedure | 16 | `limit-exceeded` |
| Array dimensions | 8 | static `limit-exceeded` (`Dim`); run-time error 9 (`ReDim`) |
| Elements of one array | 1,000,000 | static `limit-exceeded` for fixed-size arrays; run-time error 7 |
| Storage cells of an instance (§17.1) | 1,000,000 | static `limit-exceeded` (§17.1); run-time error 7; `limit-exceeded` at `createInstance` |
| String data of an instance (§17.1) | 16,777,216 scalar values | run-time error 7 |
| Call depth (including recursion and handlers) | 64 frames; the entry procedure or handler is frame 1, so 63 nested calls fit below it | run-time error 28 |
| Work units of an execution at one logical time | 100,000 | run-time error 1050 (not catchable, §9.3) |
| Work units of one `advance` call, all executions of the script host | 1,000,000 (a script host setting) | the advance stops and returns early; nothing fails (§9.3, *Partial advance*) |
| String length | 65,536 scalar values (a lower host limit also applies to string literals and folded constant strings, checked where the value is evaluated) | run-time error 14 |
| Speak / Think text | 4,096 UTF-16 code units (runtime) | run-time error 5 |
| `Sleep`, `Wait` duration | 600,000 ms | run-time error 5 |
| Requests per execution | 100,000 | run-time error 1050 |
| Characters loaded by an instance at one time | 16 (unloaded characters do not count) | run-time error 1050 |
| Branches per `Parallel` | 8 | static `limit-exceeded` |
| Queued events per instance | 64 | the event is dropped (`script-event-dropped`) |
| Active executions per instance | 1 | `instance-busy` |
| Host call arguments | 16 | static `limit-exceeded` |

Hosts may lower any limit and raise it up to twice its default, except the string length of 65,536 scalar values, which can only be
lowered (`MaxStringLength` above 65,536 is misuse); the per-advance budget is set on the script host, not by an instance's limits.
The language does not change. The static checks use the host's limits when they are given and the defaults otherwise: parsing checks script size, physical line, block and `Parallel` nesting and expression depth and nodes; validation checks statements, procedures, module variables, record types, fields, parameters, branches and host call arguments. The static checks of array elements and storage cells (§17.1) always use the defaults. The statement count is the number of statement ids (§16.1). Independently of the call-depth limit, a call
raises error 28 when the implementation's native stack runs short (a safety net). Allocation checks happen **before** storage is created and use exact arithmetic (§5.2). There is no wall-clock limit: a
script waiting for an event costs nothing, and the host can cancel it.

**Work units.** The limits on executed code count *work units*, identically in every implementation: each executed statement is
1 unit, and so is each re-evaluation of a loop header (`For`, `Do`, `While`), including the return to the top of a `Do … Loop` without a condition. A loop header's unit is charged to the loop statement, and error 1050 is raised at the statement whose unit exceeds the limit. In addition every **bulk operation** of size n costs
⌊n / 1,024⌋ units:

| Operation | Bulk operations and their n |
|---|---|
| `ReDim`, `ReDim Preserve` (each item) | two operations: the old storage's cells, and the new storage's cells |
| `Erase` | the array's cells |
| array assignment | two operations: the target's old cells, and the source's cells |
| record assignment; a record passed `ByVal` (its copy) | the record type's cells |
| procedure frame (locals, temporaries, the function result) | the frame's cells, once at allocation and once at release |
| concatenation (`&`, `+` on strings) | the result's length in scalar values |
| a call of a built-in function of §11.1–§11.4 (string built-ins; `CByte` … `CStr` are conversions and are not counted) | one operation per call: n is the result's length (when it is a String) plus the length of every String argument, in scalar values, added before ⌊n / 1,024⌋ is taken (`InStr(s, s)` with `Len(s)` = 600 costs 1 unit) |

Cells are storage cells (§17.1). An operation that raises an error costs no bulk units. `Unload`, strings from the host and conversions are not counted. Bulk units are charged with the
next statement the execution or branch runs, and the per-time limit is checked there.

### 17.1 Storage accounting

The storage limits bound the memory of an instance by two exact counts, **storage cells** and **string data**, which every
implementation maintains identically, so that error 7 happens at the same statement everywhere. The counts are a **logical** model:
they do not depend on how an implementation represents values or on its allocation overhead (the memory one cell takes differs between
platforms); only the counts, the moments at which they change and the checks below are normative.

**Storage cells.** A *storage cell* is one scalar or object location of an instance. The number of cells of a type T is:

| T | cells(T) |
|---|---|
| a scalar type, `Character`, `Resource`, a host interface type | 1 |
| a record type | the sum of cells(F) over its fields F, where a fixed-size array field contributes its element count × cells(element type) |

| Location | Cells |
|---|---|
| a module variable, a `Static` local, a local variable (`Dim` in a procedure) | cells(T) for a scalar, object or record variable; element count × cells(element type) for a fixed-size array; for a dynamic array the cells of its current storage (0 without storage) |
| a parameter passed `ByVal` | cells(T) |
| a temporary created for a `ByRef` argument that is not assignable, including an omitted `Optional` `ByRef` argument (§7.3, §7.4), and the copy an entry's `ByRef` parameter refers to (§3.2) | cells(parameter type) |
| a `Function`'s return value | cells(result type) |
| the storage of a dynamic array | element count × cells(element type) |

A `ByRef` parameter bound to an assignable argument, an array parameter, a `With` reference and every other reference (§7.4) occupy
no cell. Constants, intermediate values of expressions and the `Err` object are not
storage: an intermediate value is a scalar (a String of at most 65,536 scalar values) or a record that is consumed at once (a
`Function` result is copied into its target, or into a temporary, which is counted).

**Allocation and release.**

| Event | Effect on the counts |
|---|---|
| `createInstance` | allocates every module variable and the `Static` locals of **every** procedure (called or not) |
| evaluation of an argument that needs a temporary (§7.4) | allocates the temporary, with the string data of its value, before the value is copied into it and before the next argument is evaluated; a call that fails before its frame exists (a later argument, error 28, error 7 of the frame, cancellation) releases the temporaries it allocated |
| start of a call (a procedure, a function, an entry point or a handler), after its arguments are evaluated and after the call-depth check (error 28) | allocates its frame: its `ByVal` parameters, all its non-static locals (including fixed-size arrays and records, wherever their `Dim` stands), a `Function`'s return value and, for an entry point, the copies its `ByRef` parameters refer to; the frame takes over the call's argument temporaries |
| end of the call in any way (return, `Exit`, error, cancellation, `End`) | releases the frame, with its temporaries |
| `ReDim`, `ReDim Preserve`, array assignment | replace the array's storage; the check uses the totals after the old storage is released |
| `Erase` of a dynamic array | releases its storage; `Erase` of a fixed-size array resets its elements (cells unchanged) |
| `End`, disposal | release everything |

**String data** is the total number of Unicode scalar values of the strings held in storage cells. Every write of a string into a cell
changes it by (new length − old length): assignment, the initialization of `ByVal` parameters and temporaries, writes of a function's
return value, element and field writes, copies made by array assignment and record assignment, `Wait For` captures and every other
write. A released cell subtracts the length of its string; `ReDim` and `Erase` subtract the strings of the elements they discard or
reset.

**Limits and outcome.** Per instance (defaults): **storage cells 1,000,000**; **string data 16,777,216** scalar values; elements of one
array **1,000,000**. An allocation or write that would make a count exceed its limit is **error 7** (*Out of memory*) and changes
nothing: no frame or temporary is created, the array keeps its old storage, the cell keeps its old value. The check of a frame or a
temporary covers both its cells and the string data of its initial value. A call refused with error 7 (its frame or one of its
temporaries) raises it at the call statement in the caller; for an entry point or a handler, the execution starts and fails at once
with error 7. Because temporaries are allocated as they are made, the arguments still pending in nested calls
(`F((p), G((p), H((p))))`) count together: they can never hold copies beyond the limits. If the allocation of `createInstance` exceeds the
host's limits, the instance is refused with the runtime diagnostic `limit-exceeded`.

**Static checks** (exact arithmetic, default limits): a fixed-size array (variable or field) whose element count exceeds 1,000,000, a
record type whose cells(T) exceeds 1,000,000, and module variables plus all `Static` locals whose cells together exceed 1,000,000 are
the static error `limit-exceeded`.

**Not counted:** the `Err` object, queued events and their arguments (host input), host call arguments and results in flight, and the
interpreter's own bookkeeping (frames, references, locks, branches). These are bounded by the other limits of this section.

*Example.* `Dim path(1 To 20) As Waypoint` (§5.3) occupies 20 × (2 + 1) = 60 cells; `ReDim names(1 To 1000) As String` in a procedure
releases the previous storage of `names` and allocates 1,000 cells, and the string data grows only when strings are written into
them.

## 18. Conformance

The conformance suites are specified in CF: the CharacterScript suite (`script/`, groups S01–S17, CF §12–§13, §15) tests this
document. The runtime extensions R1–R3 are tested by new groups of the runtime suite (CF §10, C15–C17), while the original runtime
fixtures remain the `runtime-1.0` baseline with an unchanged digest (CF §2.1). An implementation of CharacterScript conforms when it
passes the script suite and the runtime suite with R1–R3.

## 19. Deferred features

Variant, Currency, Decimal, Date, LongLong/Quad, extended precision, unsigned types other than Byte; fixed-length strings; dynamic
array fields in records; functions returning arrays; `For Each`; `Split`, `Join`, `StrReverse`, `StrComp`, `Format$`, `Like`, the
`Mid$` statement; `Rnd(n)`; `Resume` (retry); `Stop`; `ParamArray`; trigonometric arguments beyond ±500,000; more character events (for
example drag) and runtime events visible to scripts; returning objects from host calls; several modules per script.

## 20. Decisions and verification status

### 20.1 Decisions

Every decision of CharacterScript 1.0 is approved by the owner; there are no open decisions and no second dialect, compatibility mode
or execution policy.

| Id | Decision | Where |
|---|---|---|
| former D-1 … D-12 | Visual Basic 6 as the foundation; 16-bit `Integer` and the scalar types of §6.1; `ByRef` as the default with `ByVal`; `Sin` … `Exp` and non-integral `^` in version 1; events at idle and non-reentrant `DoEvents`; the blocking interpreter (verified by V-1); runtime extensions R1, R2 and R3; fail-fast with explicit tolerance; `Public Sub` entry points with `Main` as the default; `Click`/`DoubleClick`; handled errors reported; `Sleep` as the script wait | throughout |
| D-13 | records (`[Private] Type … End Type`) are part of version 1; `Type` is an active keyword; `Public Type` is `not-supported` | §5.3, group S09 |
| D-14 | mathematical functions from one shared fdlibm 5.3 port, bit-exact, with the ±500,000 trigonometric argument limit; licence and numerics checked by V-2 and V-6 … V-9 (§20.2) | §6.4, §11.4 |
| D-15 | hexadecimal and octal literals are always `Long` (`&HFFFF` = 65,535) | §4.2 |
| D-16 | `Pi` is a built-in read-only constant | §11.4 |
| D-17 | `PlayState` followed by another request of the same character: the state starts and is preempted, with the warning `state-preempted`; verified by V-10 (§20.2) | §8.3, §9.1 case 6 |

The owner approved D-13 … D-17 on 2026-12-02, together with the resolutions written into this document: the record example
(`Waypoint`), positional-only arguments of built-in functions (§7.3, §11), the `Case Is` operators (§7.2), the version line (§3.1),
source positions (§4.1) and the storage accounting (§17.1).

### 20.2 Verification status

These claims are relied on by the rules above. Each is settled by the conformance suites or by inspection; until then it is
**pending**. A claim that fails is resolved by changing the specification (and its fixtures), never by an implementation-specific
behaviour.

| Id | Claim | Settled by | Status |
|---|---|---|---|
| V-1 | Sequential submission at end times produces the same per-agent runtime events as queued submission for the cases of §9.1 marked *expected equivalent* (1, 3, 4, 5, 8, 9, 10) | twin fixtures in group S10 and the runtime suite (CF §15); a difference becomes a specified case in §9.1 | **verified for .NET** for cases 1, 3, 4, 5, 8, 9 and 10 (seven twin pairs of S10; case 4 on the runtime suite's `behavior` character); cases 2, 6, 7 and 11 are specified differences covered by other S10 and S11 fixtures |
| V-2 | The fdlibm ports in C#, TypeScript and Swift are bit-identical with fdlibm 5.3 (no FMA contraction, no extended precision) | the vectors `vectors/MathVectors.json` (CF §12.5) and the S05 fixtures in all three SDKs | **verified for .NET on arm64**: 13.0 million differential results against the fdlibm 5.3 C reference (compiled with `-O0 -ffp-contract=off`) plus all `MathVectors.json` vectors, bit-identical at every JIT tier and in Debug and Release builds; the C reference gives identical vectors on arm64 and x86-64. .NET on x64, TypeScript and Swift pending |
| V-3 | The VB6 behaviour this document cites for operator result types, `0 / 0`, `0 ^ -1`, Single/Double formatting thresholds and block-header `Resume Next` is VB6's (§1) | comparison with MS-VBAL 2.4 (a VB6 implementation was not run); the rules here are normative regardless | **verified** against MS-VBAL: result types of `+ - *` (Single with Long → Double, 5.6.9.3), `/` (5.6.9.3.5), unary `-` of Byte (5.6.9.3.1), `\` and `Mod` (5.6.9.3.6), logical operators on Single and Double (Long, 5.6.9.8); `0 / 0` error 6 and x / 0 error 11 (5.6.9.3.5); `0 ^ b` with b < 0 error 5 and `0 ^ 0` = 1 (5.6.9.3.7); block-header `Resume Next` continues after the block (5.4.4.2 with 5.4.2.8: a block statement ends at its closing keyword). Formatting: MS-VBAL 5.5.1.2.4 gives 7 / 15 integral digits and the large-magnitude switch to scientific notation as §11.3; the small-magnitude switch and the rounding are CharacterScript's own (§11.3). *Note:* MS-VBAL 5.6.9.3.6 words the `Mod` result as an absolute value; §6.3's sign of the dividend is CharacterScript's rule |
| V-4 | Every SDK's runtime has the session setters used by `Scale`, `IdleEnabled`, `SoundEffectsEnabled`, `BalloonEnabled`, `SpeechEnabled` (§8.3) | inspection of each SDK; missing setters become runtime additions | **verified** for .NET and Swift (where the sound-effects setter is the property `soundEffects`); JavaScript pending (its repository was not available for inspection) |
| V-5 | The platform inflaters (the system zlib on Apple platforms, .NET `DeflateStream`, `DecompressionStream`) allow end-of-stream and trailing-data detection inside an entry (CP §2.3, §10.2) | group P02 (CF §15) | **resolved** by the method of CP §10.2 step 1: the claim is false for .NET `DeflateStream` (it ignores trailing data and often reports truncation silently). Implementations must not rely on a platform inflater to report trailing or truncated input |
| V-6 | (D-14) `__ieee754_pow` returns integral powers whose exact result is representable exactly (§6.4) | math vectors | **verified** (7.5 million cases) |
| V-7 | (D-14) `Tan` never returns an infinite result for \|x\| ≤ 500,000 (§11.4) | analysis of `__kernel_tan` and the math vectors | **verified** (largest magnitude about 1.6156E+18) |
| V-8 | (D-14) for \|x\| ≤ 500,000 the argument reduction uses only the medium-range path of `__ieee754_rem_pio2` | inspection and the math vectors near the limit (the reference harness aborts on the large-argument path) | **verified**: the medium-range path covers high words ≤ `0x413921FB`, \|x\| < 1,647,100 (about 2²⁰·π/2; the fdlibm comment "2¹⁹·π/2" is inaccurate) |
| V-9 | (D-14) the fdlibm 5.3 licence permits the ports in the SDKs, with its notice preserved | licence review | **verified**: the Sun notice permits use, copying, modification and distribution with the notice preserved; the SDKs reproduce it in `THIRD-PARTY-NOTICES.md` |
| V-10 | (D-17) the runtime starts a `PlayState` request submitted to an empty queue at e, and the next request submitted at e preempts it through its exit path (§9.1 case 6) | S10 fixtures | **verified** (S10-playstate-preempted: the state request starts and is cancelled `interrupted` by the next `Play` at t = 0) |
