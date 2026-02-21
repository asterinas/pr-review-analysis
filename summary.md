# Asterinas Code Review Best Practices

A summary of conventions, idioms, and best practices distilled from the entire
PR review history of [asterinas/asterinas](https://github.com/asterinas/asterinas).

**Dataset**: 1,853 PRs with reviews, 15,536 inline comments, 3,464 review-level
comments.

**Top reviewers**: tatetian (4,823 comments), lrh2000 (4,424), StevenJiang1110
(1,547), junyang-zh (928).

---

## Table of Contents

1. [Naming Conventions](#1-naming-conventions)
2. [Idiomatic Rust Patterns](#2-idiomatic-rust-patterns)
3. [Unsafe Code Discipline](#3-unsafe-code-discipline)
4. [Error Handling](#4-error-handling)
5. [Correctness and Bug Prevention](#5-correctness-and-bug-prevention)
6. [Code Simplification](#6-code-simplification)
7. [API Design](#7-api-design)
8. [Visibility and Encapsulation](#8-visibility-and-encapsulation)
9. [Performance](#9-performance)
10. [Concurrency and Synchronization](#10-concurrency-and-synchronization)
11. [Documentation and Comments](#11-documentation-and-comments)
12. [Testing Practices](#12-testing-practices)
13. [Code Structure and Organization](#13-code-structure-and-organization)
14. [Type System and Generics](#14-type-system-and-generics)
15. [Memory and Resource Management](#15-memory-and-resource-management)
16. [Commit and PR Hygiene](#16-commit-and-pr-hygiene)
17. [Logging and Debugging](#17-logging-and-debugging)

---

## 1. Naming Conventions

Asterinas enforces strict, Rust-idiomatic naming across the entire codebase.
Names must be accurate, unabbreviated, and follow Rust API Guidelines.

### 1.1 Omit `get_` prefix on simple getters

Simple accessor methods use the bare noun, not a `get_` prefix. Only methods
that perform computation or have side effects use a verb prefix.

> *"The Rust naming convention is that for simple getter methods, skip the
> `get_` prefix."* — PR #1488

> *"Simply call this method `create` to comply with Rust naming convention,
> which requires every method name to start with a verb (unless the method is a
> getter)."* — PR #900

### 1.2 No abbreviations — use full English words

Abbreviated or jargon-derived names must be replaced with accurate, full English
words. Linux-inherited shorthand is not acceptable.

> *"Write in plain English. `subdir` is not a valid English word. The right word
> is `descendant`."* — PR #855

> *"Naming it as `sb_options` or `fs_mount_options`. Obviously, we cannot
> abbreviate `superblock` as `super`."* — PR #2432

> *"To follow Rust's naming convention for abbreviations, rename this type to
> `IoMemoryArea`."* — PR #1783

### 1.3 Names must accurately reflect behavior

If a name can be misread to imply the wrong behavior, side effect, or ownership,
it must be corrected immediately.

> *"Can we rename this method to `can_alloc_free_region_exact`? The method name
> is really confusing. I thought its return already means memory allocation."*
> — PR #2712

> *"This `deleted_watches` variable name is confusing. It looks like a set of
> removed watches, but it is actually a count. Rename it to
> `removed_nr_subscribers`."* — PR #2083

> *"This variable name is misleading. It is not a PCI device, but a Virtio
> transport object."* — PR #328

### 1.4 Avoid plural type names

Types representing a single conceptual unit should not be named in the plural
form, as it creates awkward names when creating collections of the type.

> *"I usually avoid naming types in the plural form. You will get trouble naming
> an array of such items. Consider calling it `LocalWorkerPool` instead of
> `LocalWorkers`."* — PR #307

### 1.5 Follow Rust CamelCase and acronym capitalization

Enum variants and type names follow Rust's CamelCase convention. Acronyms follow
Rust API Guidelines (`IoMem` not `IOMem`).

> *"In Rust, the fields of an enum should be in CamelCase, even for
> abbreviations."* — PR #269

> *"The API naming convention should follow the Rust style, rather than Intel
> SDM. In Rust style, this function should be named `get_ve_info`."* — PR #354

### 1.6 Prefer domain-accurate terminology over Linux jargon

Choose accurate English or Rust-ecosystem terminology rather than inheriting
poorly-chosen Linux names.

> *"`xtime` in Linux, like many others, has some only-god-knows-why
> poorly-chosen names. Forget about Linux. Think of what is best for
> Asterinas."* — PR #721

> *"Tasklets have an awful and confusing name — they have nothing to do with
> tasks. Think of a better name like `Taskless`, which shows the connection
> with Linux's historical tasklet while emphasizing the payload won't execute
> in a task context."* — PR #754

### 1.7 End closure variables with `_fn`

Variables holding closures or function pointers must signal they are callable by
ending with `_fn`. Treating a closure variable as if it were a data object
misleads readers.

> *"End a closure's name with `_fn` so the reader knows it is a function. From
> this line alone, it would seem that a signal object has been taken from
> `kernel_signal`. But in fact, `kernel_signal` is a closure to send signals.
> This is a huge surprise for the reader."* — PR #395

---

## 2. Idiomatic Rust Patterns

The project strongly favors standard Rust idioms: iterators, early returns, the
`?` operator, builder patterns, and established crate conventions over bespoke
solutions.

### 2.1 Use early returns and `let-else` to flatten nesting

Multiple consecutive `is_some()` checks or redundant `if let` chains should be
collapsed into a single early-return using `let...else`.

> *"There are essentially three separate checks for `entry.is_some()`. They
> should be combined into one:
> `let Some(closed_file) = removed_entry else { return None; };`"* — PR #1217

> *"Improve readability by moving the error handling into the branch:
> `let VmQueryResult::Mapped { ... } = cursor.query().unwrap() else { return Err(...) };`"*
> — PR #1017

### 2.2 Prefer iterators over collecting into `Vec`

Expose an `iter()` method rather than a method that collects all items into a
`Vec`. Iterators give callers flexibility to choose between holding a lock while
iterating or collecting.

> *"When the operation on each process is lightweight, dumping all processes into
> a `Vec` seems too costly. A more desirable approach is adding an `iter`
> method."* — PR #599

> *"Standard Rust collections offer iterators through the `iter` method.
> Introducing bespoke solutions to widespread coding challenges can be
> counterproductive."* — PR #307

### 2.3 Use the `?` operator, not chains of `.unwrap()`

The `?` operator should propagate errors idiomatically. `.unwrap()` without
justification is a code smell.

> *"The code can be simplified with `?`:
> `let tsc_info = cpuid.get_tsc_info()?`"* — PR #2273

> *"Avoid unnecessary `unwrap()` at this point. We can use an empty command line
> to at least make the kernel boot: `cmdline.unwrap_or("")`"* — PR #2260

### 2.4 Avoid unnecessary `Box::leak` and `'static` lifetimes

`Box::leak` to obtain a `'static` reference is a last resort. Proper lifetime
management should be used, and the `'static` bound removed when a shorter
lifetime suffices.

> *"It should be trivial to remove the `'static` lifetime from
> `spawn_user_process`'s argument. Using `Box::leak` should be our last
> resort."* — PR #101

### 2.5 Use builder pattern for complex struct construction

When constructing a struct involves many fields or optional configuration, the
builder pattern avoids requiring callers to fill every field directly.

> *"Maybe it is a good idea to apply the builder pattern to `Metadata` to
> simplify its construction code."* — PR #57

> *"Having a constructor method of `RamInode` would vastly simplify the code
> here. There are too many details in the inode structure leaked here."*
> — PR #57

### 2.6 Prefer `impl Trait` over custom trait definitions for simple closures

Creating a custom trait to replace what `impl Fn(...)` already expresses adds
unnecessary complexity. Use `impl FnOnce`, `impl Fn`, etc., directly.

> *"This `MapOp` trait and the helper functions look an unnecessarily complex
> solution. The very design goal can be fulfilled in a more idiomatic way:
> changing the signature to use
> `impl FnOnce(MapInfo) -> MapProperty`."* — PR #713

### 2.7 Use `loop { break value }` instead of auxiliary flag variables

Auxiliary boolean or flag variables used to signal loop exit should be replaced
with the `loop { break value; }` idiom.

> *"The `flag` variable is unnecessary. The loop can be simplified:
> `let next_task = loop { match action { ReschedAction::SwitchTo(next_task) => break next_task, ... } };`"*
> — PR #990

### 2.8 Follow established codebase conventions, don't invent new ones

When a convention already exists in the codebase, follow it. Consistency matters
more than personal preference.

> *"There is no existing practice to use `*` in the safety section. I'd prefer
> not to create a new practice that will lead to consistency problems. We can
> use `-` instead."* — PR #2677

> *"All concurrent wait-related APIs should be refactored to align with Rust
> std. Our `wait_until_or_timeout` should be named
> `wait_timeout_while`."* — PR #675

---

## 3. Unsafe Code Discipline

Every `unsafe` block and `unsafe fn` requires rigorous documentation and
justification. Soundness is argued explicitly, never assumed.

### 3.1 Mandatory `// SAFETY:` comment on every `unsafe` block

Every `unsafe` block must have a `// SAFETY:` comment that explains why the
operation is sound. This is non-negotiable, even when the safety is "obvious."

> *"As a rule, every usage of `unsafe` should be explained. There are over 30
> locations of `unsafe`, many lack a safety comment. This rule should be upheld
> despite how clever or confident you are."* — PR #836

> *"Can you add safety comments to distinguish the safety requirement of this
> function and the satisfied requirement of the operations in the `unsafe`
> block?"* — PR #1271

### 3.2 Precise `# Safety` sections on `unsafe fn`

Every `unsafe fn` must have a `# Safety` doc section stating exactly what the
caller must guarantee — not implementation details or side effects.

> *"In a Safety section, we explain the additional pre-condition to use an
> `unsafe` function safely. 'This function may disable the local IRQs' is NOT
> such a pre-condition."* — PR #752

> *"The second point of the trait's safety requirement seems missing: 'a zeroed
> PTE represents an absent entry'. Same for all other
> `unsafe impl PteTrait for`."* — PR #2595

### 3.3 Minimize and encapsulate `unsafe` scope

Repeated `unsafe` patterns should be wrapped in a single safe or unsafe helper.
Callers should never repeat the same safety reasoning in multiple places.

> *"The `unsafe` block has been repeated four times. It should have been wrapped
> in a safe method so that you only need to write the safety reason once."*
> — PR #836

> *"Is this method always safe? Even when the address is invalid? If not, it
> should be marked `unsafe` and a safety section added."* — PR #354

### 3.4 Soundness must be argued, not assumed

Implementors must reason explicitly about soundness. Reviewers independently
verify claims and flag unsound code.

> *"An enum cannot have a safety invariant because all of its fields are public.
> Therefore, implementing `from_raw`/`into_raw` for such an enum is never
> sound."* — PR #2042

> *"Assume a user writes `impl PodUsize for u32`, then the user can transmute
> `u32` to `usize` which is UB. The best way is marking the trait `unsafe` and
> adding a safety condition."* — PR #1822

### 3.5 Unsafe traits must have well-defined invariants

When a trait is `unsafe` to implement, the doc must clearly state the invariants
the implementor must uphold.

> *"I think `PageTableEntryTrait` should be an `unsafe` trait, since its
> implementation affects memory safety."* — PR #918

> *"We should make the safety requirements stricter than all types that
> implement the trait, rather than claiming the requirement depends on the
> concrete type."* — PR #1937

---

## 4. Error Handling

The project enforces disciplined error handling: propagate with `?`, avoid
silent swallowing of errors, and choose between panicking and graceful handling
deliberately.

### 4.1 No `unwrap()` on fallible paths — propagate with `?`

Using `.unwrap()` in kernel code where failure is legitimate is rejected. The `?`
operator should be used to propagate errors.

> *"Here introduces a potential kernel panic by using `unwrap()` on a result
> that can be `Err`. We should handle this error case gracefully instead of
> panicking."* — PR #2083

> *"The code can be simplified with `?`:
> `let tsc_info = cpuid.get_tsc_info()?`"* — PR #2273

### 4.2 Don't use `unwrap_or(false)` to hide bugs — prefer explicit `unwrap()`

When an operation cannot logically fail given correct program state, silently
defaulting hides bugs. Prefer an explicit `unwrap()` that panics loudly.

> *"Use `unwrap()`. Don't use `unwrap_or(false)`, which only hides bugs."*
> — PR #2364

> *"Remove all the useless `index < REL_COUNT` checks. If they contain
> incorrect values, the code should panic so we can notice the bug. These `if`
> checks hide bugs."* — PR #2364

### 4.3 Error messages must be informative and consistent

Error messages passed to `Error::with_message` or `expect()` must be descriptive
and semantically consistent with the `Errno` they are paired with.

> *"Revise error handling:
> `Error::with_message(Errno::EINVAL, "the color map index is out of bounds")`"*
> — PR #2216

> *"We could just `unwrap` `CString::from_vec_with_nul(buffer)` since
> `byte == 0`. If it fails this is a bad system state. Returning `E2BIG` when
> this happens is not the right way."* — PR #623

### 4.4 No blocking/fallible operations while holding spinlocks

Holding a spinlock while performing I/O or fallible allocation risks deadlock.
Restructure code to release locks before entering fallible code paths.

> *"Doing I/O after acquiring a spin version of `RwLock` may cause deadlock.
> Consider: 1. Replace `RwLock` with `RwMutex`. 2. Keep `RwLock` but avoid
> doing I/O when holding it."* — PR #246

---

## 5. Correctness and Bug Prevention

Reviewers demand rigorous correctness reasoning about concurrency, atomicity,
memory ordering, and invariant preservation.

### 5.1 Concurrent state must be protected by appropriate locks

Using atomics without careful analysis of all race conditions is rejected.
Shared mutable state must be protected by a proper lock or justified atomics
with correct ordering.

> *"Do not use `Atomic*` unless it's really necessary. If you decide to use it,
> you must carefully consider all race conditions; this PR does not consider them
> at all, which is just wrong."* — PR #2017

> *"This is an abuse of `Arc`'s reference counting for an unrelated purpose. I
> don't even think it's very correct because it's likely racy."* — PR #2434

### 5.2 Critical sections must not be split across lock boundaries

Operations that must be atomic (check + conditional action) must happen under the
same lock acquisition. Moving a comparison outside the critical region is a
correctness bug.

> *"In the original implementation, this comparison is within the critical
> region protected by the lock. But in the new implementation, the comparison is
> moved out of the critical region, which is wrong."* — PR #1114

> *"Splitting a ready list into two lists means the same `EpollEntry` can appear
> in both lists at the same time if race conditions happen, so it can be
> returned twice."* — PR #1361

### 5.3 `volatile` does not fix data races

`read_volatile`/`write_volatile` do not resolve data races and do not provide
acquire/release memory ordering. Proper synchronization is required.

> *"Neither `PodOnce` nor `read_volatile`/`write_volatile` can provide
> Release/Acquire semantics, so it is literally wrong. Also,
> `read_volatile`/`write_volatile` cannot solve a data race problem at all."*
> — PR #1822

> *"Whether the memory is typed or not, when we try to access the memory with
> `ptr::copy` concurrently, it is still undefined behavior in Rust."* — PR #895

### 5.4 Fix root causes, not symptoms

When a bug or invariant violation is identified, fix the root cause rather than
adding defensive checks that paper over the symptom.

> *"If you have decided to do non-trivial work here, you can simply fix the root
> cause. `parse_kernel_commandline` is wrong because `paddr_to_vaddr` is
> missing."* — PR #1783

> *"Remove all the useless `index < REL_COUNT` checks. These checks are
> unnecessary if the values are correct. If they contain incorrect values, the
> code should panic so we notice the bug."* — PR #2364

---

## 6. Code Simplification

Reviewers consistently push for simpler, flatter, more direct code. Redundant
abstractions, unnecessary wrappers, and clever indirections are rejected.

### 6.1 Extract coherent logic into named helper functions

Long or complex sequences forming a coherent sub-task should be extracted into
named helper functions with clear signatures.

> *"To improve readability, wrap the above lines into a high-level function
> called `parse_shebang_line`. Now the recursive logic can be expressed
> cleanly."* — PR #136

> *"Having a constructor method of `RamInode` would vastly simplify the code
> here. There are too many details leaked."* — PR #57

### 6.2 Collapse redundant state into simpler types

Redundant wrapper types, unnecessary `Inner` structs, or intermediate state
holders that track what could be modeled with existing types should be removed.

> *"Since we no longer have distinct bound and unbound states, I don't think we
> need a separate `Inner` type. That simplifies the code and makes it easier to
> follow."* — PR #2412

> *"We need something like `Bound::Endpoint == Unbound::Endpoint`, which becomes
> unnecessarily verbose. Could we consider removing this trait?"* — PR #2032

### 6.3 Remove redundant comments that state the obvious

Comments that restate what the code already makes clear add noise without value.

> *"Mentioning the project name here is NOT doing the reader any favor. Given
> the context, it is crystal clear. Please do not include unnecessary,
> redundant, or superficial information in comments."* — PR #632

> *"Remove this comment. It does not exist for `KeyCodeMap::new` and I don't
> think it makes much sense. It's very obvious."* — PR #2364

### 6.4 Avoid "magical" abstractions — prefer explicit code

Closures returning closures, custom traits that duplicate simple function
signatures, and other layered indirections make code harder to understand for no
gain.

> *"I am particularly uncomfortable with the two functions of `cache_policy_op`
> and `perm_op`, which take a closure to return a new closure. This is too
> magical and implicit."* — PR #713

> *"This programming pattern of looking up the device in the IRQ handler is bad
> practice. It introduces unnecessary complexity, making the code less readable
> and efficient."* — PR #647

### 6.5 Prefer `Drop` trait for automatic cleanup

Cleanup logic that always executes when a struct goes out of scope should use the
`Drop` trait, eliminating the need for explicit exit/cleanup methods.

> *"Having `exit_current_session` and `exit_all` methods are unnecessary. The
> `Session` struct implements `Drop`. Thanks to this, the test code is greatly
> simplified."* — PR #2771

### 6.6 Eliminate redundant `Option` wrapping

When a type is always present, wrapping it in `Option` adds unnecessary
complexity at every usage site.

> *"Refactors `ThreadName` code to eliminate `Option<ThreadName>` by making
> thread names always present rather than optional. This simplifies the API and
> removes unnecessary nested `Option` handling."* — PR #2518

---

## 7. API Design

APIs should be simple, explicit, and aligned with Rust standard library
conventions. Clever abstractions are rejected in favor of clear signatures.

### 7.1 Prefer simple, explicit signatures over clever abstractions

Higher-order functions returning closures, custom traits wrapping plain closures,
and complex type gymnastics are rejected in favor of straightforward signatures.

> *"Letting a method be both a getter and setter is very unconventional in Rust
> style. I suggest: 1. Break the original `brk` method into two:
> `program_break` and `set_program_break`."* — PR #2708

> *"I don't think it's clear which fields in `msg_hdr` are input and which are
> output. Maybe we can have a better API? Is it possible to put output fields
> into the return type?"* — PR #702

### 7.2 Align API naming with Rust standard library conventions

APIs should follow the naming, phrasing, and structural conventions established
by Rust's `std` library, not conventions from Linux, Intel SDM, etc.

> *"Now that I know Rust std chooses the `while` condition instead of the
> `until` condition, our `wait_until_or_timeout` API should be named
> `wait_timeout_while`."* — PR #675

> *"The API naming convention should follow Rust style. Following Rust
> convention, the name is concise (without the `tdg` prefix), consistent, and
> clear."* — PR #354

### 7.3 Prefer iterators over bulk collection returns

When iterating is the primary use case, expose `iter()` rather than returning a
`Vec`. Let callers choose between holding a lock while iterating or collecting.

> *"Dumping all processes into a `Vec` seems too costly. A more desirable
> approach is adding an `iter` method."* — PR #599

### 7.4 Constructor variants for optional complexity

Follow Rust conventions: a simple `new()` for the common case and
`with_capacity()`/builder for the complex case.

> *"I think we should follow `Vec`'s API by providing two constructors —
> `PageCache::new` and `PageCache::with_capacity`."* — PR #426

### 7.5 Avoid impossible API contracts

If a function's signature is structurally impossible to satisfy correctly, the
signature must be redesigned rather than worked around.

> *"When fixing this bug, you must have realized that the current signature of
> `read_blocks_async` is impossible. Keeping an insane API is not an option."*
> — PR #2853

> *"The function signature should target the API user, not the implementer."*
> — PR #2430

---

## 8. Visibility and Encapsulation

Default to the most restricted visibility. Never expose more than necessary.
Fields behind getters, no `unsafe` in public API.

### 8.1 Default to the most restricted visibility

Start private, then widen to `pub(super)`, `pub(crate)`, or `pub` only when an
actual external consumer requires it.

> *"Always prefer private visibility. Do not use `pub` or `pub(crate)` unless
> you really have to. There are a number of locations where unnecessary
> `pub(crate)` is added. Remove all of them."* — PR #1624

> *"No methods/types in this module should be public. They should be
> `pub(super)`/`pub(in crate::arch)`/`pub(crate)`. Try to use the most
> restricted one."* — PR #2260

### 8.2 Do not expose `unsafe` functions in the public API

Unsafe functions must not appear in the public API surface of OSTD or any crate
with external users. Give them `pub(crate)` at most.

> *"Do not expose an `unsafe` function to OSTD users. They are not allowed to
> call `unsafe` functions. Give such unsafe methods `pub(crate)` visibility."*
> — PR #1792

> *"Mark this function `pub(crate)` as it should not be available to OSTD
> users."* — PR #752

### 8.3 Avoid redundant visibility qualifiers

Adding `pub(crate)` to methods of a `pub(crate)` type, or `pub` to items inside
a private module, is redundant noise.

> *"Adding `pub(crate)` to methods is redundant as the type itself already has
> `pub(crate)` visibility."* — PR #1829

> *"It is crystal clear that the method's parent item, `PrivateStruct`, is
> private. So the `pub` modifier only affects accessibility within the item, not
> from outside."* — PR #2036

### 8.4 Encapsulate fields behind getters

Making fields public when a simple getter method would do is consistently
flagged. The getter provides the right place for naming conventions.

> *"Do not break object encapsulation unless absolutely necessary. Make this
> field private and add a simple getter method."* — PR #2561

---

## 9. Performance

Performance on critical paths is taken very seriously. Changes to hot paths must
be benchmarked. Unnecessary copies, allocations, and O(N) algorithms are
rejected.

### 9.1 Avoid O(N) algorithms on hot paths

System call dispatch, CPU scheduling enqueue, and frequent query operations must
not introduce O(N) complexity. Demand sub-linear alternatives.

> *"The `select_cpu` method is on the critical path as it is called upon every
> enqueue operation. I don't think it is a good idea to add O(N) complexity,
> where N is the number of CPUs."* — PR #1790

### 9.2 Benchmark before accepting changes to critical paths

Any change to a syscall dispatch path, lock-acquisition path, or scheduler path
must be validated with a concrete benchmark before acceptance.

> *"This is on the critical path of system call handling. Could you run the
> `getppid` system call benchmark in LMbench to ensure that no noticeable
> overhead is introduced?"* — PR #1523

> *"I conducted the `getpid` test on my local SEV machine, and it shows this PR
> introduces an average overhead of 2.4%. The system call path is very sensitive
> to performance."* — PR #2166

### 9.3 Minimize unnecessary copies and allocations

Extra data copies — serializing to a stack buffer before writing, cloning an
`Arc` when a reference suffices, copying into a `Vec` when an iterator would do —
are flagged.

> *"This `to_bytes` method introduces one extra data copy per event: first
> copying to the stack, then copying into the writer. Why not copy the event
> directly to the writer?"* — PR #2561

> *"`Arc::clone` is not for free. Ideally, we want to allow users to use a
> `&DmaStream` if keeping a reference is enough."* — PR #1495

### 9.4 Use `debug_assert` over `assert` for correctness-only checks

Assertions verifying invariants that should never fail in correct code belong in
`debug_assert!`, not `assert!`. Release builds should not pay the cost.

> *"Consider using `debug_assert` when appropriate to optimize release builds.
> In this PR, I think almost all `assert` statements should be replaced with
> `debug_assert`."* — PR #269

### 9.5 Prefer zero-cost by default, opt-in overhead

Abstractions should carry no cost when the expensive feature is not used. Make
the zero-cost case the default.

> *"Having `Subject` as a unified event notifier is cool. But making it zero
> cost is even cooler. For users like file table where filters are not needed,
> storing `Option<F>` in every item is a complete waste of memory."* — PR #193

> *"The `VmFrame` API must allow the user to choose whether memory is zeroed or
> not. Zeroing upon allocation when the user will explicitly initialize later is
> a waste of time."* — PR #240

### 9.6 No premature optimization without evidence

Performance optimizations must be justified with data. Introducing complexity to
solve a non-existent problem is rejected.

> *"The benefit of this optimization is negligible as the user code allocating a
> segment almost always needs to initialize the pages, whose cost is already
> O(N) and much greater."* — PR #836

> *"Are you sure that the overhead of a simple spinlock has a significant (or at
> least observable) impact? Do you have any data to support your argument?"*
> — PR #1286

---

## 10. Concurrency and Synchronization

Concurrency code is reviewed with extreme rigor. Lock ordering, atomic
correctness, memory ordering, and race condition analysis are all demanded
explicitly.

### 10.1 Never do I/O or blocking operations while holding a spinlock

Holding a spinlock while performing I/O or blocking operations is a deadlock
hazard. Use a sleeping mutex or restructure to drop the lock first.

> *"Doing I/O after acquiring a spin version of `RwLock` may cause deadlock.
> Consider: 1. Replace `RwLock` with `RwMutex`. 2. Keep `RwLock` but avoid
> doing I/O when holding it."* — PR #246

> *"This forces `File::poll` to run in atomic mode since we've held
> `file_table().lock()`. In our current codebase, this is wrong because some
> file types try to grab a mutex."* — PR #1521

### 10.2 Don't use atomics casually — protect compound state with locks

When multiple atomic fields must be updated in concert, use a lock. Only use
atomics when a single value is genuinely independent.

> *"Do not use `Atomic*` unless really necessary. If you do, you must carefully
> consider all race conditions. For example, how do you make sure two concurrent
> calls to `new_line` won't mess up the console?"* — PR #2017

> *"The two methods manipulate an atomic integer without the protection of the
> rwlock. So it is entirely unclear to me whether the `listen` method would
> behave properly under various race conditions."* — PR #196

### 10.3 Use the weakest correct memory ordering

Atomic memory orderings should be the weakest that is provably correct.
`Relaxed` for simple counters; `Acquire`/`Release` only for establishing
happens-before relationships.

> *"Use `Relaxed` for `ruid`, `euid`, etc. `Acquire` and `Release` are used to
> establish happens-before relationships. No user code of these fields uses them
> for synchronization. So `Relaxed` is enough."* — PR #1371

### 10.4 Establish and enforce a consistent lock order

Two locks that can be acquired in different orders by different code paths is a
potential deadlock. Hierarchical lock order must be established and documented.

> *"No guarantee for consistent lock order. May lead to deadlock."* — PR #826

> *"The controller's lock cannot be taken here because
> `with_process_cgroup_locked` will lock two inner mutexes and break the
> parent-first lock order."* — PR #2282

### 10.5 Check-before-wait fast paths must not introduce TOCTOU races

The optimization of checking a condition before registering a waiter must check
after registering the waiter to avoid losing wakeup events.

> *"How do you deal with the situation where the event occurs just after
> `cond()` and just before `prepare_wait()`? A network packet arrives exactly at
> that time. Events can really occur at any time."* — PR #743

> *"This is a fast path. It should be done before constructing the waiter. Since
> it's for performance, it should be done by its users (`wait_until` and
> `wait_until_or_timeout`)."* — PR #721

---

## 11. Documentation and Comments

Documentation must be precise, non-redundant, and follow Rust conventions
(RFC 505). Backtick formatting, consistent bullet styles, and comprehensive
public API coverage are enforced.

### 11.1 Use backticks for types and identifiers in doc comments

Type names, method names, and code identifiers in doc comments must be wrapped in
backticks for rustdoc rendering.

> *"Should we use `` `VmFrame` ``, `` `Vmo` `` instead of `VmFrame`, `Vmo` in
> comments? At least doing it in doc comments can help us get better
> documentation."* — PR #632

### 11.2 Follow RFC 505 summary line conventions

The first line of a doc comment is third-person singular present indicative
("Returns", "Creates", "Acquires"), concise, one sentence.

> *"The summary line should be written in third person singular present
> indicative form. Write `Returns` instead of `Return`."* — PR #2260

> *"Try to make the summary sentence concise. Don't cram all the information
> into the first sentence."* — PR #1976

### 11.3 `# Safety` sections use `-` bullet points, not `*`

The project convention is to use `-` bullets in `# Safety` sections, not `*`
asterisks. This is enforced for consistency.

> *"There is no existing practice to use `*` in the safety section. I'd prefer
> not to create a new practice that leads to consistency problems. Use `-`
> instead."* — PR #2677

### 11.4 `TODO`/`FIXME` in `//` comments, not `///` doc comments

Internal notes like `TODO` and `FIXME` are not user-facing documentation and
must use regular `//` comments, not `///` doc comments.

> *"`TODO` should be added as regular comments, not doc comments:
> `// TODO: ...`"* — PR #2036

> *"These are not valid doc comments because they don't describe what the method
> does. Make them normal comments."* — PR #2027

### 11.5 Avoid redundant or obvious comments

Comments that state only what the code already makes obvious are worse than no
comment — they add noise without insight.

> *"Mentioning the project name here is NOT doing the reader any favor. Given
> the context, it is crystal clear. Please do not include unnecessary,
> redundant, or superficial information."* — PR #632

> *"Do not mention I/O memory here. It distinguishes tracked and untracked
> mappings. That's all. Comments must be precise and not overreach."* — PR #2099

### 11.6 Comprehensive doc coverage for all public APIs

All public items — especially syscall handlers, public structs/enums, and
macro-generated methods — must have doc comments.

> *"The function signature is missing documentation. Consider adding a doc
> comment describing purpose, parameters, return values, and error conditions.
> This is especially important for syscall implementations."* — PR #2552

---

## 12. Testing Practices

Every bug fix requires a regression test. New syscalls require both gvisor tests
and manual test programs. Tests must verify user-visible behavior, not
implementation internals.

### 12.1 Regression test required for every bug fix

When a bug is fixed, a test that would have caught the bug must accompany the
fix.

> *"Thanks for adding the unit test. I just wonder why you don't add the
> regression test mentioned in the issue? It can ensure our behavior is
> consistent with Linux."* — PR #1559

> *"Could you add a unit test to show the exact panicking bug that this PR is
> trying to fix?"* — PR #2962

### 12.2 New syscalls need both gvisor test enablement and manual tests

When a new syscall is implemented: (1) enable matching gvisor test suite entries;
(2) if none exist, add a manual test program under `regression/apps/`.

> *"Could you add a test case? The preferable approach is to enable existing
> gvisor test cases. If gvisor doesn't include a test, add a manually-written
> test program under `regression/apps`."* — PR #706

> *"Could you please add a test case in `regression/test/network` to demonstrate
> the case you try to solve?"* — PR #467

### 12.3 Test user-visible behavior, not implementation internals

Unit tests should validate observable, user-facing outcomes. Testing
implementation details makes tests brittle.

> *"I was surprised that the unit test checks this output signature. Isn't this
> an implementation detail? The unit test should check user-visible behaviors.
> Most importantly, check the `coverage.profraw` file is generated."* — PR #2203

### 12.4 De-duplicate test helper code

Repeated boilerplate in test setup should be extracted into shared helpers, just
like production code.

> *"These blocks of code are repeated four times across the test files. Such
> duplicated code is highly undesirable. All we need to do is modify
> `util.rs`."* — PR #1045

### 12.5 Cost-effective CI test matrix

Balance coverage and cost. Use KVM by default for speed, only selectively
disable it for tests that specifically need it.

> *"We need to balance between coverage and cost. Running the entire integration
> test with KVM enabled again after doing it with KVM disabled is not cost
> effective."* — PR #1015

---

## 13. Code Structure and Organization

One logical concept per file. Module hierarchy mirrors conceptual relationships.
Split large files. Place primary types at the top.

### 13.1 One logical concept per file; split large files

When a file grows long or contains multiple distinct concepts, split it. Each
syscall, each major data structure, deserves its own file.

> *"In the system call layer, each system call is significant enough to have a
> dedicated file. Move `TimerfdFile` out of the syscall layer into
> `kernel/src/time` and extract each syscall function into a separate file."*
> — PR #2037

> *"This file is quite long. It is more preferable to put the xattr-related code
> into a separate module."* — PR #1899

### 13.2 Group related things together; primary type first

Within a file, the primary type or trait should appear at the top. Supporting
enums, configs, and helpers follow.

> *"Put the `Apic` trait, which is the top of this module, at the top of this
> file and move `DivideConfig` to a less important position."* — PR #248

> *"We should group related things together to enhance code readability. We
> should be consistent so the code looks better."* — PR #2511

### 13.3 Module hierarchy mirrors logical relationships

Directory and module structure should reflect conceptual relationships. Tightly
coupled types belong under a shared parent module.

> *"I suggest extracting `mount.rs` and `dentry.rs` into a separate module. The
> combination of mount points and dentries enables one to look up the path of an
> inode in a FS."* — PR #758

> *"There are too many system calls to put these SCML files under the same
> folder. I suggest reorganizing into subfolders like
> `namespaces-cgroups-and-security/`,
> `file-and-directory-operations/`."* — PR #2577

### 13.4 Symbols at the correct abstraction layer

Functions belonging to a specific subsystem should be placed in that subsystem's
module, not hoisted to the crate root.

> *"This function should not be added to the root module of `aster-frame`. There
> is the `trap` module, which is most related to IRQ. Move the function there."*
> — PR #750

---

## 14. Type System and Generics

Use the type system to enforce invariants at compile time. Prefer generics for
flexibility, traits for compile-time guarantees, and enums over trait objects
when variants are known.

### 14.1 Use generics to allow both owned and borrowed access

Parameterize over the container type (e.g., `Dma: Deref<DmaStream>`) so callers
can choose between `Arc`, `Box`, or plain reference.

> *"Ideally, we want to allow users of `DmaStreamSlice` to use a `&DmaStream`
> if keeping a reference is enough, and take ownership if necessary. Refactor:
> `pub struct DmaStreamSlice<Dma: Deref<DmaStream>> { ... }`"* — PR #1495

### 14.2 Use `CoerceUnsized` instead of manual conversions

Instead of explicit `from()`/`into()` conversion methods between `Segment<M>`
and `Segment<dyn FrameMeta>`, use the `CoerceUnsized` trait.

> *"Check out `CoerceUnsized`. We tell the compiler it is safe to treat
> `Segment<M: FrameMeta>` as `Segment<dyn FrameMeta>`. This is more efficient
> and ergonomic than calling `from` or `into`."* — PR #1724

### 14.3 Traits must provide compile-time guarantees, not runtime promises

A trait should only be implemented when it can guarantee the invariant for ALL
instances. A `NonOverlap` trait is misuse if overlapping instances can still be
constructed.

> *"`NonOverlap` is no good. A trait is supposed to provide compile-time
> promises held by any instance of `T: U`. But one can instantiate instances of
> `Arc<VmMapping>` that overlap because the property is not enforced by the type
> system."* — PR #509

### 14.4 Use `Box<dyn Trait>` instead of `Arc<dyn Trait>` when sharing is unnecessary

When a value has a single owner, `Box<dyn Trait>` avoids reference-counting
overhead and makes ownership clearer.

> *"Changing `file_io` from `Option<Arc<dyn FileIo>>` to
> `Option<Box<dyn FileIo>>`. Reference-counting here is not necessary for some
> cases like `/dev/null` where creating a `Box<Null>` needs no heap
> allocation."* — PR #2564

### 14.5 Prefer enum over trait objects when variants are known

When the set of variants is known and closed, an enum is preferable to
`Box<dyn Trait>` for both performance and pattern-matching expressiveness.

> *"It is almost always a good idea to model important concepts in a system with
> Rust types. This way you have all the tools — methods, traits, associated
> types, associated consts — to model the concept in the most appropriate way."*
> — PR #754

---

## 15. Memory and Resource Management

RAII for all resource acquisition/release. Avoid `Box::leak`. Distinguish typed
vs. untyped memory. Mark memory-safety-affecting functions as `unsafe`.

### 15.1 RAII for all resource acquisition and release

Resources (IRQ enable/disable, port numbers, file handles, DMA buffers) must use
RAII via the `Drop` trait. Manual `enable()`/`disable()` calls are rejected.

> *"How about using RAII for disabling/enabling IRQs so users can never forget
> enabling after disabling? `fn disable_local() -> DisabledLocalIrqGuard`. The
> guard automatically enables when dropped."* — PR #164

> *"I think you can use RAII to automatically recycle the port number:
> `impl Drop for BoundSocket { fn drop(&mut self) { VSOCK_GLOBAL.recycle_port(self.port); } }`"*
> — PR #720

> *"We prefer using lexical lifetime so the Rust compiler can insert drop
> automatically, instead of adding `drop` manually."* — PR #1144

### 15.2 Avoid `Box::leak` and `Arc` cycles that prevent `Drop`

`Box::leak` to produce `'static` references is a last resort. `Arc` references
in collections that prevent `Drop` (creating leaks) must use `Weak` instead.

> *"Using `Box::leak` should be our last resort."* — PR #101

> *"`BTreeSet<KeyableArc<AbstractHandle>>` will cause a memory leak, since
> `AbstractHandle::drop` can never be called if the reference count does not
> reach zero."* — PR #1210

### 15.3 Typed vs. untyped memory must be distinguished

The codebase distinguishes typed memory (kernel objects) from untyped memory
(DMA buffers, page cache). APIs must not blur this distinction.

> *"We need to differentiate pages and frames. A frame means untyped memory. But
> `FrameMetaRef` can track pages that are not frames, including typed memory.
> The proposed changes have blurred the concept."* — PR #836

> *"This map cannot be a safe function because if `paddr` refers to a typed
> memory page, then user space could access and alter the typed memory,
> affecting kernel memory safety."* — PR #408

### 15.4 Memory-safety-affecting functions must be marked `unsafe`

Functions that access raw I/O memory, write to MSRs, map physical addresses, or
could corrupt kernel state must be marked `unsafe`.

> *"Depending on the specific MSR, writing to it may have system-wide impact,
> affecting memory safety. So this method should be marked `unsafe`."* — PR #354

> *"This map cannot be a safe function because if `paddr` refers to a typed
> memory page, user space could alter it, affecting kernel memory safety."*
> — PR #408

---

## 16. Commit and PR Hygiene

Atomic commits, capitalized imperative verb titles, linear git history. Squash
fix-ups, rebase onto main, and link issues with `Fixes #NNN`.

### 16.1 One commit = one logical change that compiles

Each commit does one thing and compiles successfully in isolation. Intermediate
WIP commits must be squashed. Large commits must be split.

> *"Write atomic commits. An atomic commit does one single thing and should
> compile successfully. Intermediate commits are unwanted; they should be
> merged."* — PR #1149

> *"The commit 'Decouple Vmo from VmMapping' should have been broken into
> atomic ones. It includes at least four separate atomic commits."* — PR #1017

### 16.2 Capitalized imperative verb, no trailing period, no conventional-commit prefixes

Commit titles start with a capitalized verb (`Add`, `Fix`, `Refactor`,
`Remove`). No `fix:`/`feat:` prefixes. No trailing period.

> *"Always start a commit message with a verb: `add` a feature, `remove` a
> module, `fix` a bug, `polish` some docs. First letter capitalized. No
> trailing period."* — PR #266

> *"As you can see from the commit log, we currently use 'Do something' as the
> commit message instead of 'fix/feat: do something'. It would be better to
> follow the convention."* — PR #2343

### 16.3 Commit messages must accurately describe what changed

The commit title must honestly reflect what changed. Vague, misleading, or
outdated messages are flagged.

> *"Isn't this a separate bugfix? It has nothing to do with Github tags. This
> commit title should NOT mention 'Github tag'. This is misleading."* — PR #1943

> *"Thanks for the revision. Now the code looks good. But the commit message is
> outdated."* — PR #2700

### 16.4 Squash fix-ups, maintain linear history

Linear git history (no merge commits). Fix-up commits from review must be
squashed before merging.

> *"The practice is to maintain a linear Git history. Merge commits are not
> allowed. Do `git rebase` to rebase your feature branch to the latest main."*
> — PR #424

> *"Please squash the last two commits into one. We prefer each commit to be
> atomic."* — PR #2877

### 16.5 Use `Fixes #NNN` to auto-close related issues

When a commit or PR resolves a tracked issue, include `Fixes #NNN` so GitHub
auto-closes the issue on merge.

> *"If any of those issues are resolved after this PR is merged, we can add
> `Fixes #XYZ` to the PR description or commit message so they are
> automatically closed."* — PR #632

### 16.6 Rebase onto latest main before review/merge

PRs must be rebased onto the current main branch to avoid CI failures from
already-fixed bugs upstream.

> *"Rebase to the latest main branch to fix the probably random CI failures
> caused by bugs already fixed on the latest main."* — PR #1609

---

## 17. Logging and Debugging

Use the standard `log` crate exclusively. Choose appropriate log levels. Remove
debug prints before merging. Log messages must be lowercase, consistent, and
informative.

### 17.1 Use `log` crate's standard macros exclusively

The project standardizes on the `log` crate (`trace!`, `debug!`, `info!`,
`warn!`, `error!`). Custom output functions, `println!`, and hand-rolled serial
print macros are rejected.

> *"Use the widely-used `log` crate, which solves exactly the problem that
> `register_output` does. Every component can use logging macros (`info!`,
> `debug!`, etc.)."* — PR #74

### 17.2 Choose appropriate log levels

Statements firing on every interrupt or packet use `trace!`. `info!` for rare
events. `debug!` for development diagnostics. Mismatched levels are flagged.

> *"Are they just debug statements? I think it's too noisy, consider removing or
> `log::trace`."* — PR #1403

> *"Actually, it was previously `log::info` (so it won't be printed if the log
> level is `warn`/`error`)? Why did it become `early_println` now?"* — PR #2494

### 17.3 Log messages: lowercase, consistent format, informative content

Log messages must be lowercase, punctuation-consistent, and include relevant
identifiers or state values. Format must match neighboring log statements.

> *"Make the log formats consistent with other logs in this file:
> `log::debug!("i8042 keyboard unmapped scancode {:?} dropped")`"* — PR #2364

> *"This should be `debug!("notify send queue: sent {} packets")` to make the
> log message reliable — otherwise you have to guess if the log contains all
> packets."* — PR #1726

### 17.4 Remove debug-only prints before merging

Code containing `[DEBUG]` string prefixes, raw `println!`, or other temporary
messages must be cleaned up before merge.

> *"Debug message should be removed before merging to production. The prefix
> `[DEBUG]` indicates this is intended for development/debugging purposes
> only."* — PR #2670

### 17.5 Feature-gated verbose logging for subsystem-specific debug output

Logging too expensive or verbose for even debug builds uses feature-flag-gated
compile-time macros for zero-overhead compilation in production.

> *"For future expansion, I suggest adding a macro `sched_debug`. The macro can
> be used the same way as `debug!` macro, gated by
> `config::SCHED_DEBUG_LOG`."* — PR #624
