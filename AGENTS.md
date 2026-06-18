# Core Frontend Framework - Complete Definition

**Version:** 0.5.0  
**Repository:** https://github.com/icevelez/Core  
**License:** MIT

## Table of Contents

1. [Framework Overview](#framework-overview)
2. [Architecture](#architecture)
3. [Core Concepts](#core-concepts)
4. [Reactivity System](#reactivity-system)
5. [Template System](#template-system)
6. [Components](#components)
7. [Control Flow](#control-flow)
8. [Form Input Bindings](#form-input-bindings)
9. [Lifecycle Hooks](#lifecycle-hooks)
10. [Element Directives](#element-directives)
11. [Context & Dependency Injection](#context--dependency-injection)
12. [Included Libraries](#included-libraries)
13. [Integration & Deployment](#integration--deployment)
14. [API Reference](#api-reference)

---

## Framework Overview

### What is Core?

Core is a **browser-first JavaScript framework** for building modern web applications using:
- HTML components
- Fine-grained reactivity
- Runtime compiler optimizations
- **No mandatory build pipeline required**

Core enables developers to leverage modern web platform capabilities (ES Modules, Import Maps, HTML Templates, DOM APIs) to create responsive applications directly executable in the browser.

### Key Features

- **No Build Step Required** - Use Core directly in the browser with ES modules
- **Single-File Components** - Combine HTML, JavaScript, and CSS in `.html` files
- **Fine-Grained Reactivity** - Automatic tracking and updates only affected DOM nodes
- **Browser-Native** - Built on standard web platform APIs
- **Flexible Syntax** - Template system supports multiple directive styles
- **Lightweight** - Core runtime is optimized for minimal overhead
- **Incremental Adoption** - Works alongside existing server-rendered or traditional stacks

### Use Cases

Core is well-suited for:
- Interactive websites and dashboards
- Single-Page Applications (SPAs)
- Embedded widgets and reusable component libraries
- Progressive enhancement on existing pages
- Internal tools and admin interfaces
- Server-rendered applications with interactive components

### Philosophy

Core explores different tradeoffs than traditional frameworks:

**Core Favors:**
- Browser-native development
- Runtime flexibility
- Incremental adoption
- Fine-grained updates
- Minimal tooling requirements

**Other Frameworks May Provide:**
- Larger component ecosystems
- TypeScript-first workflows
- More extensive tooling
- Additional build-time optimizations

---

## Architecture

### Project Structure

```
/core                    # Core runtime and parser
  /parser
    /handlebar.js        # Template compiler (Handlebar syntax)
  /runtime.js            # Core reactivity engine
/lib                     # Optional utility libraries
  /router.js             # Client-side router
  /manager.js            # State management utility
  /util.js               # Utility functions
  /validtype.js          # Type validation
/documentations          # Framework documentation
/changelog               # Version history
/src                     # Test/demo applications
```

### Core Runtime (`runtime.js`)

The Core runtime is a single JavaScript file (~41KB unminified) containing:

**Reactive System:**
- Signal creation and tracking
- Effect execution and batching
- Dependency graph management
- Microtask scheduling

**Component System:**
- Component compilation
- Component instantiation
- Mount/unmount lifecycle
- Props and slots handling

**DOM Updates:**
- Template rendering
- Attribute/text updates
- Event delegation
- Element directive execution

**Block System:**
- Control flow block caching
- Conditional rendering
- List rendering
- Async rendering

### Template Parser (`core/parser/handlebar.js`)

Compiles single-file components into executable JavaScript:

1. **Extraction Phase**
   - Parses `<script>`, `<style>`, and template sections
   - Extracts component logic

2. **Compilation Phase**
   - Analyzes template syntax
   - Generates DOM instructions
   - Identifies reactive dependencies
   - Creates event handlers

3. **Optimization Phase**
   - Caches DOM fragments
   - Pre-compiles expressions
   - Generates efficient render functions

---

## Core Concepts

### 1. Single-File Components (SFCs)

SFCs are the primary way to author UI in Core. Each component combines logic, template, and styles in a single `.html` file.

**Structure:**

```html
<script>
    // Component logic (JavaScript)
    import { signal } from "core";
    
    export default function() {
        const [count, setCount] = signal(0);
    }
</script>

<style>
    /* Component styles (CSS) - optional */
    button {
        padding: 0.5rem 1rem;
    }
</style>

<!-- Component template (HTML) -->
<button on:click="() => setCount(count() + 1)">
    Count is: {{ count() }}
</button>
```

**Benefits:**
- Encapsulation - All component concerns in one place
- Maintainability - Easy to find and modify component parts
- Reusability - Simple to share components across projects
- No build step - Works directly in the browser

### 2. Component Entry Points

Applications are loaded and mounted using the component system:

```js
import { component } from "core/handlebar";
import { mount } from "core";

const App = await component("App.html");
mount(App, "#app");
```

### 3. Reactivity Model

Core uses **fine-grained reactivity** based on signals:
- State changes trigger precise DOM updates
- Only affected nodes are re-rendered
- No virtual DOM diffing
- Microtask batching for performance

### 4. Component Hierarchy

Applications organize components in tree structures:

```
App (root)
├── Header
├── MainContent
│   ├── Sidebar
│   └── ArticleList
│       └── Article
└── Footer
```

Each component instance maintains:
- Its own reactive state
- Its own lifecycle
- Isolated scope from sibling components

---

## Reactivity System

### Signals - Reactive State Container

Signals are the foundation of Core's reactivity. A signal is a reactive container holding a value.

**Creation:**

```js
import { signal } from "core";

const [getter, setter] = signal(initialValue);
```

Returns an array with two functions:
- `getter()` - Reads current value and tracks dependency
- `setter(newValue)` - Updates value and notifies dependents

**Why Function-Based?**

The getter function allows Core to intercept reads:
```js
count()  // Getter called - dependency tracked
```

If signals exposed plain values:
```js
const count = 0;  // No opportunity to track
```

Core couldn't establish dependency relationships.

### Primitive Signals

Store primitive values:

```js
const [name, setName] = signal("John");
const [age, setAge] = signal(25);
const [enabled, setEnabled] = signal(true);
```

**Supported Types:**
- String, Number, Boolean
- BigInt, Symbol
- Null, Undefined

### Object & Array Signals

Signals can contain complex data structures:

```js
const [user, setUser] = signal({
    name: "John",
    age: 25
});

const [todos, setTodos] = signal(["Buy milk", "Walk dog"]);
```

**How It Works:**

Core returns a **reactive proxy** instead of the original object:

```js
const proxy = user();
console.log(proxy === originalObject);  // false

proxy.name = "Jane";  // Triggers reactivity
```

**Lazy Nested Proxies:**

Nested proxies are created only when accessed:

```js
const [user] = signal({
    profile: {
        settings: {
            theme: "dark"
        }
    }
});

// profile proxy created on access
const profile = user().profile;

// settings proxy created on access
const settings = profile.settings;
```

### Array Mutations

Array methods automatically trigger reactivity:

```js
const [todos, setTodos] = signal([]);

todos().push("New task");
todos().splice(0, 1);
todos().sort();
```

Core tracks these mutations and notifies dependents.

### Unsupported Types

The following types are not currently reactive (they store state in ways Core cannot observe):

- `Map`, `Set`, `WeakMap`, `WeakSet`
- `Date`, `URL`, `URLSearchParams`
- Other built-in classes with private/internal state

**Workaround:** Convert to plain objects or arrays:

```js
// Instead of:
const [users] = signal(new Map());

// Use:
const [users] = signal([
    ["john", { age: 25 }],
    ["jane", { age: 30 }]
]);
```

### DOM Update Timing

State updates are immediate, but DOM updates are batched asynchronously using the microtask queue:

```js
setCount(1);
// DOM may not be updated yet

await next_tick();
// DOM is now updated
```

### Effect System

Effects are reactive functions that automatically re-run when dependencies change.

**Creation:**

```js
import { effect } from "core";

effect(() => {
    console.log(count());
});
```

**Dependency Tracking:**

```
Signal change
    ↓
Notify dependencies
    ↓
Queue affected effects
    ↓
Flush microtask queue
```

**Lifecycle:**

Effects run automatically whenever tracked signals change. They are useful for:
- Side effects (logging, API calls)
- Manual DOM manipulation
- Coordinating reactive behavior

**Options:**

```js
effect(fn, {
    track_inner_effect: false  // Don't auto-dispose inner effects
});
```

### Memoized Values

Cache computed results to avoid repeated calculations:

```js
import { memo } from "core";

const double = memo(() => count() * 2);
```

**Behavior:**
- Tracks dependencies
- Caches result
- Recomputes only when dependencies change
- Updates batched asynchronously

**When to Use:**

Use `memo()` for expensive computations. Use plain functions for cheap calculations:

```js
// Cheap - use function
const double = () => count() * 2;

// Expensive - use memo
const expensive = memo(() => {
    // Heavy computation
    return processLargeDataset(items());
});
```

**Update Order:**

Core maintains a specific update order:

```
Signal Changes
    ↓
Memo Updates
    ↓
Effects
    ↓
DOM Updates
```

This ensures effects always see current memo values.

---

## Template System

### Handlebars Syntax

Core uses an HTML-based template syntax inspired by Handlebars:

```html
<h1>{{ message }}</h1>
<input :value="name()" />
<button on:click="increment">Click</button>
```

### Text Interpolation

Replace template expressions with evaluated values:

```html
<span>Greetings! {{ message }}</span>
```

Updates automatically when `message` changes.

### Attribute Bindings

The `:` prefix evaluates an attribute value as JavaScript:

```html
<div :value="dynamicValue"></div>
<div :class="isLarge() ? 'big' : 'small'"></div>
<div :id="`item-${index}`"></div>
```

### Event Binding

The `on:` prefix attaches event listeners:

```html
<button on:click="increment">Click</button>
<input on:input="(e) => setName(e.target.value)" />
<form on:submit="(e) => { e.preventDefault(); submit(); }">
```

**Event Object:**

The native DOM event is automatically passed to handlers.

**No Event Modifiers:**

Event behavior is handled explicitly in the handler:

```html
<!-- Instead of on:submit.prevent -->
<form on:submit="(e) => { e.preventDefault(); submitForm(); }">
```

### Event Delegation

Core uses internal event delegation:
- Events registered through centralized layer
- Lower memory overhead
- Consistent handling for dynamic elements
- Transparent to developers

### Actions (Use Directives)

The `use:` prefix attaches custom behavior to elements:

```html
<input use:auto_focus />
<div use:tooltip="{ text: 'Help text' }"></div>
<div use:click_outside="closeMenu"></div>
```

**Action Signature:**

```js
function myAction(element, value) {
    // Initialize behavior
    
    return () => {
        // Cleanup when element is removed
    };
}
```

### Raw HTML Rendering

```html
<div use:html="htmlString"></div>
```

**Warning:** Only use with trusted content - XSS vulnerability with untrusted HTML.

### Expressions Only

Template expressions must be single JavaScript expressions:

```html
<!-- Valid -->
{{ condition ? "yes" : "no" }}
{{ formatDate(date) }}

<!-- Invalid -->
{{ var x = 1 }}
{{ if (condition) { ... } }}
```

---

## Components

### Defining Components

Components are `.html` files with exported default function:

```html
<script>
    export default function() {
        // Component logic
    }
</script>

<p>Component template</p>
```

### Component Lifecycle

**Phases:**
1. Creation - Component function runs, state initialized
2. Mount - Element inserted to DOM
3. Updates - Reactive state changes trigger updates
4. Destroy - Component unmounted and cleaned up

### Mounting Components

Components must be loaded and mounted:

```js
import { component } from "core/handlebar";
import { mount } from "core";

const App = await component("App.html");
mount(App, "#app");
```

**Multiple Instances:**

Each instance has isolated state and lifecycle:

```js
const App1 = await component("App.html");
const App2 = await component("App.html");

mount(App1, "#container-1");
mount(App2, "#container-2");
```

### Using Components Within Components

Import and use components inside other components:

```html
<script>
    import { component } from "core/handlebar";
    
    export const UserCard = component("./UserCard.html");
</script>

<UserCard />
<UserCard />
<UserCard />
```

Each instance is independent with its own state.

### Component Props

Pass data from parent to child components:

**Parent:**

```html
<UserCard name="John" age="25" />
<UserCard :name="currentName" :age="currentAge" />
```

Static props are strings. Reactive props use `:` prefix.

**Child:**

```html
<script>
    export default function(props) {
        console.log(props.name);
        console.log(props.age);
    }
</script>

<h1>{{ props.name }}</h1>
<p>{{ props.age }}</p>
```

Props are read-only from child's perspective. Use `on:` events or context for child-to-parent communication.

### Component Slots

Allow parent components to provide custom content:

**Child Component:**

```html
<div class="card">
    <header>
        <h2>{{ title }}</h2>
    </header>
    <CoreSlot />
</div>
```

**Parent Component:**

```html
<Card title="Welcome">
    <p>This content is inserted into the slot</p>
</Card>
```

Slot content can include other components.

### Composition Patterns

**Container/Presentational Pattern:**

```html
<!-- Container.html -->
<script>
    import { component } from "core/handlebar";
    import { signal } from "core";
    
    const Presentational = await component("./Presentational.html");
    
    export default function() {
        const [count, setCount] = signal(0);
    }
</script>

<Presentational :count="count" :increment="() => setCount(count() + 1)" />
```

**Wrapper Components:**

```html
<Button>
    <Icon />
    Click Me
</Button>
```

---

## Control Flow

### Conditional Rendering - `{{#if}}`

Render sections conditionally:

```html
{{#if condition}}
    <h1>Visible</h1>
{{/if}}
```

**With else:**

```html
{{#if show}}
    <h1>Visible</h1>
{{:else}}
    <h1>Hidden</h1>
{{/if}}
```

**With else-if:**

```html
{{#if status === "loading"}}
    <p>Loading...</p>
{{:else if status === "error"}}
    <p>Error!</p>
{{:else}}
    <p>Success</p>
{{/if}}
```

**Behavior:** When condition changes, Core mounts/unmounts the corresponding block.

### List Rendering - `{{#each}}`

Render lists of items:

```html
{{#each items as item}}
    <p>{{ item().name }}</p>
{{/each}}
```

**With Index:**

```html
{{#each items as item, index}}
    <p>{{ index }} - {{ item().name }}</p>
{{/each}}
```

**Empty State:**

```html
{{#each items as item}}
    <p>{{ item().name }}</p>
{{:empty}}
    <p>No items</p>
{{/each}}
```

**Important:** Each item is a value accessor function, not a direct variable:

```html
<!-- Correct -->
<p>{{ item().name }}</p>

<!-- Wrong -->
<p>{{ item.name }}</p>
```

This allows Core to track fine-grained reactivity within loops.

**How It Works:** Core tracks each item and updates only changed nodes when the array mutates.

### Async Rendering - `{{#await}}`

Handle asynchronous values:

```html
{{#await userPromise}}
    <p>Loading...</p>
{{:then user}}
    <p>Hello {{ user.name }}</p>
{{:catch error}}
    <p>Error: {{ error.message }}</p>
{{/await}}
```

**Optional Bindings:**

```html
{{#await data}}
    <p>Loading...</p>
{{:then}}
    <p>Loaded successfully</p>
{{:catch}}
    <p>Something went wrong</p>
{{/await}}
```

**State Transitions:**

```
pending → fulfilled → rejected
```

Each state renders corresponding block.

### Pluggable Control Flow

Control flow is decoupled from the runtime. Alternative syntaxes can be supported:

**Current (Handlebars):**

```html
{{#if condition}}
    <p>Content</p>
{{/if}}
```

**Possible Alternatives:**

```html
<!-- Alpine-style -->
<div x-if="condition"></div>

<!-- Blazor-style -->
<div @if="condition"></div>
```

All compile to the same internal instruction format. The runtime only understands the normalized representation.

---

## Form Input Bindings

### Manual Binding

Combine attribute binding and event listeners:

```html
<input 
    :value="name()" 
    on:input="(e) => setName(e.target.value)" 
/>
```

This creates one-way flow from state → UI, then listens for changes.

### Two-Way Binding with `use:bind`

The `use:bind` action creates automatic two-way synchronization:

```html
<input type="text" use:bind="['value', name, setName]" />
```

**Signature:**

```
['property', getter, setter]
```

- `property` - DOM property to bind (e.g., `"value"`, `"checked"`)
- `getter` - Reactive getter function
- `setter` - Reactive setter function

**Supported Types:**

```html
<!-- Text Input -->
<input type="text" use:bind="['value', text, setText]" />

<!-- Checkbox -->
<input type="checkbox" use:bind="['checked', enabled, setEnabled]" />

<!-- Date Input -->
<input type="date" use:bind="['value', date, setDate]" />

<!-- Select Dropdown -->
<select use:bind="['value', selected, setSelected]">
    <option value="a">Option A</option>
    <option value="b">Option B</option>
</select>

<!-- Textarea -->
<textarea use:bind="['value', content, setContent]"></textarea>
```

**How It Works:**

The action:
1. Reads signal value into DOM
2. Listens for DOM changes (input/change event)
3. Updates signal on user interaction
4. Maintains sync in both directions

---

## Lifecycle Hooks

### `on_mount`

Runs when component is mounted to DOM:

```js
import { on_mount } from "core";

on_mount(() => {
    console.log("Component mounted");
    
    // Optional: Return cleanup function
    return () => {
        console.log("Mount cleanup");
    };
});
```

**Use Cases:**
- Fetch data
- Set up subscriptions
- Start timers
- Initialize third-party libraries

### `on_destroy`

Runs when component is unmounted:

```js
import { on_destroy } from "core";

on_destroy(() => {
    console.log("Component destroyed");
    // Clean up resources
});
```

**Use Cases:**
- Clean up subscriptions
- Cancel pending requests
- Clear timers
- Remove event listeners

### Lifecycle Order

```
Component Function Executed
        ↓
Component Mounted (on_mount)
        ↓
Reactive Updates
        ↓
Component Unmounted (on_destroy)
```

---

## Element Directives

### Creating Element Directives

Element directives are functions that attach behavior to DOM elements:

```js
function focus(element) {
    element.focus();
}

function tooltip(element, options) {
    // Attach tooltip behavior
}
```

**Signature:**

```js
function directive(element, value) {
    // Optional: return cleanup function
    return () => {
        // Cleanup
    };
}
```

### Using Element Directives

Attach to elements with `use:` prefix:

```html
<input use:focus />
<button use:tooltip="{ text: 'Click me' }"></button>
```

### Lifecycle

Element directives run when elements are created. Changing the argument value does not re-run the directive.

```html
<div use:my_directive="value"></div>
<!-- Changing value doesn't re-run my_directive -->
```

### Common Patterns

**Auto Focus:**

```js
function auto_focus(element) {
    element.focus();
}
```

**Click Outside Handler:**

```js
function click_outside(element, callback) {
    document.addEventListener("click", (event) => {
        if (!element.contains(event.target)) {
            callback();
        }
    });
    
    return () => document.removeEventListener("click", ...);
}
```

**Resize Observer:**

```js
function resize(element, callback) {
    const observer = new ResizeObserver(() => {
        callback(element.getBoundingClientRect());
    });
    
    observer.observe(element);
    
    return () => observer.disconnect();
}
```

**Intersection Observer:**

```js
function lazy_load(element, options) {
    const observer = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting) {
            element.src = element.dataset.src;
            observer.unobserve(element);
        }
    }, options);
    
    observer.observe(element);
    
    return () => observer.disconnect();
}
```

### Element Directives vs Components

**Element Directives:** For behavior/effects on existing elements
```html
<input use:auto_focus />
```

**Components:** For creating new UI
```html
<UserCard />
```

---

## Context & Dependency Injection

### Providing Context

Share values with descendant components using `set_context()`:

```js
import { set_context } from "core";

export default function() {
    set_context("theme", "dark");
}
```

### Consuming Context

Access provided values in descendants using `get_context()`:

```js
import { get_context } from "core";

export default function() {
    const theme = get_context("theme");
    console.log(theme);  // "dark"
}
```

### Context Hierarchy

Values are resolved by walking up the component tree:

```
App (sets "user" → "Admin")
├── Dashboard (reads "user" → "Admin")
└── Settings (sets "user" → "User")
    └── Profile (reads "user" → "User")
```

Inner providers shadow outer ones.

### Reactive Context

Context values can contain signals:

**Provider:**

```js
const [theme, setTheme] = signal("dark");

set_context("theme", {
    theme,
    setTheme
});
```

**Consumer:**

```js
const { theme, setTheme } = get_context("theme");

const toggle = () => {
    setTheme(theme() === "dark" ? "light" : "dark");
};
```

Changes propagate automatically to all consumers.

### Context Keys

Use strings or symbols:

```js
// String key
set_context("theme", value);

// Symbol key (prevents collisions)
const THEME_KEY = Symbol();
set_context(THEME_KEY, value);
```

Symbols recommended for libraries to avoid key collisions.

### Use Cases

- Theme management
- Authentication state
- Localization
- Router instances
- Shared services
- Form state coordination

---

## Included Libraries

### Router Library (`router.js`)

Lightweight hash-based client-side router.

**Installation:**

```js
import { Router } from './lib/router.js';
```

**Core API:**

```js
// Current pathname
Router.path_name  // "#/users/15" → "/users/15"

// Route matching
Router.match('/users/:id');
// → { is_match: true, params: { id: '15' } }

// Navigation
Router.goto('/dashboard');
Router.goto('/search', { q: 'router' });

// Query parameters
Router.search_params.get('page');
Router.set_search_param('page', '5');
Router.remove_search_param('page');

// Path parameters
Router.path_param.get('id');
```

**Features:**
- Static routes
- Dynamic path parameters (`:paramName`)
- Wildcard routes (`/*`)
- Query/search parameters
- Programmatic navigation
- Pattern caching for performance

**Example:**

```js
if (Router.match('/users/:id').is_match) {
    const userId = Router.path_param.get('id');
    loadUser(userId);
}
```

### Manager Library (`manager.js`)

State management utility for coordinating state across components.

### Utility Library (`util.js`)

Common utility functions for:
- Array/object manipulation
- String formatting
- Type checking
- DOM utilities

### ValidType Library (`validtype.js`)

Type validation and runtime type checking:
- Schema validation
- Type assertion
- Runtime type guards

---

## Integration & Deployment

### Browser Requirements

- **ES Module Support** - Modern browsers (2017+)
- **Import Maps** - Modern browsers (2020+)
- **Template Element** - All modern browsers
- **Proxy Support** - All modern browsers

### Setup Patterns

**With CDN:**

```html
<html>
    <head>
        <script type="importmap">
            {
                "imports": {
                    "core": "https://cdn.jsdelivr.net/gh/icevelez/Core@master/core/runtime.js",
                    "core/handlebar": "https://cdn.jsdelivr.net/gh/icevelez/Core@master/core/parser/handlebar.js"
                }
            }
        </script>
    </head>
    <body>
        <div id="app"></div>
        <script type="module">
            import { component } from "core/handlebar";
            import { mount } from "core";
            
            const App = await component("App.html");
            mount(App, "#app");
        </script>
    </body>
</html>
```

**With Local Copy:**

Update import map to reference local files instead of CDN.

**With Build Pipeline (Optional):**

Core works with existing pipelines:
- Rollup
- Vite
- esbuild
- WebPack

### Server Integration

Core integrates with existing server frameworks:
- Django
- Laravel
- Rails
- Express
- Bun
- PHP

**Pattern:** Serve Core files and components, enhance server-rendered HTML with interactive components.

### No Build Step Approach

The browser-first approach eliminates build complexity:

1. Write components as `.html` files
2. Import maps alias Core URLs
3. Browser loads modules directly
4. No transpilation needed
5. Live reload works naturally

### Deployment

**Minimum Files Needed:**
- `index.html` - Entry point
- `App.html` - Root component
- Any component files (`.html`)
- Core files (from CDN or local copy)

**Optimization:**
- Minify components
- Compress CSS
- Cache component files
- Use HTTP/2 push for critical files

---

## API Reference

### Core Module (`core`)

**Reactivity:**
```js
import { signal, effect, memo, next_tick } from "core";
```

**Components:**
```js
import { mount, on_mount, on_destroy } from "core";
```

**Context:**
```js
import { set_context, get_context } from "core";
```

**Signals:**

```js
const [getter, setter] = signal(initialValue);

getter()           // Read value, track dependency
setter(newValue)   // Update value
```

**Effects:**

```js
effect(() => {
    // Runs whenever tracked signals change
    console.log(count());
});

effect(fn, { track_inner_effect: false });
```

**Memoization:**

```js
const memoized = memo(() => expensiveComputation());
// Cached, recomputes only on dependency change
```

**Next Tick:**

```js
await next_tick();
// Waits for DOM updates to complete
```

**Mounting:**

```js
mount(component, selectorOrElement);
// Renders component into DOM
```

**Lifecycle:**

```js
on_mount(() => {
    // Called when component mounted
    return () => {
        // Optional cleanup
    };
});

on_destroy(() => {
    // Called when component unmounted
});
```

**Context:**

```js
set_context(key, value);
const value = get_context(key);
```

### Handlebar Module (`core/handlebar`)

```js
import { component } from "core/handlebar";

const Component = await component("Path/To/Component.html");
```

Returns a compiled component function ready to mount.

### Template Syntax

**Interpolation:**
```html
{{ expression }}
```

**Attribute Binding:**
```html
:attribute="expression"
```

**Event Binding:**
```html
on:eventName="handler"
```

**Element Directive:**
```html
use:directiveName="value"
```

**Conditional:**
```html
{{#if condition}} ... {{/if}}
{{#if condition}} ... {{:else}} ... {{/if}}
```

**List:**
```html
{{#each items as item}} ... {{/each}}
{{#each items as item, index}} ... {{/each}}
```

**Async:**
```html
{{#await promise}} ... {{:then}} ... {{:catch}} ... {{/await}}
```

**Slot:**
```html
<CoreSlot />
```

---

## Summary

Core is a **browser-first reactive framework** that enables building modern applications without mandatory build tooling. It combines:

1. **Fine-Grained Reactivity** - Automatic tracking and minimal DOM updates
2. **Component-Based Architecture** - Reusable, encapsulated UI pieces
3. **HTML-First Templates** - Familiar syntax close to the web platform
4. **Browser-Native APIs** - Leverages modern JavaScript features
5. **Flexible Integration** - Works in existing applications

The framework is particularly well-suited for developers who prefer:
- Minimal build complexity
- Direct browser development
- Fine control over reactivity
- Incremental adoption
- Standards-based approach

For more information, visit: https://github.com/icevelez/Core
