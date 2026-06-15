# Python Programming Foundations: Recursion, OOP, and Complexity

## Course Lecture Transcript (Synthetic Study Guide)

---

### Lecture: Python CS - Recursion & Induction
**Professor:** [Professor Sora]  
**Transcribed Content:**

"Hello, everyone. Grab a cup of warm tea, get comfortable, and let's delve into one of the most powerful paradigms in computer science: **Recursion**. 

Many developers find recursion difficult to wrap their heads around because it seems self-referential. In simple terms, a recursive function is a function that calls itself to solve a smaller instance of the same problem. 

Think of a set of Russian nesting dolls. If I want to find the tiny prize inside the innermost nesting doll, my process is recursive:
1. If the current doll cannot be opened further because it is the smallest, I have found the prize. In computer science, we call this the base case.
2. Otherwise, I open the current outer doll, and repeat the exact same process on the smaller doll inside. In computer science, we call this the recursive step.

Every correct recursive function must have these two parts:
- **Base Case**: The conditional branch that stops the recursion. Without it, your code will keep executing until it runs out of memory, raising a `RecursionError` which is commonly known as a **Stack Overflow**.
- **Recursive Step**: The part of the function where it invokes itself, ensuring the input becomes smaller or simpler so that it eventually reaches the base case.

Let's look at the classic mathematical representation of factorial ($n!$):
- Base case: $0! = 1$
- Recursive step: $n! = n \times (n - 1)!$

In Python, we implement this as:

```python
def factorial(n):
    if n == 0:
        return 1
    return n * factorial(n - 1)
```

[Professor Sora]: When we call `factorial(3)`, Python allocates a new **Stack Frame** on the **Call Stack** for `factorial(3)`. Since `n` is not `0`, it spawns another stack frame for `factorial(2)`, which pauses the parent frame. This continues down to `factorial(0)`. Once `factorial(0)` returns `1`, the stack frames are popped off in Last-In, First-Out (LIFO) order, propagating the values back up.

Here are our core vocabulary definitions for today:
- **Base Case**: The terminating condition in a recursive function that stops further self-calls.
- **Recursive Step**: The phase of a recursive function where the function calls itself with a reduced input.
- **Call Stack**: The stack data structure used by Python to store activation records and track active function calls.
- **Stack Overflow**: An error that occurs when the call stack exceeds its limit, usually due to infinite recursion.

Now, let's talk about efficiency. Recursion is beautiful, but it can be memory-intensive because each call adds a new frame to the stack. If your recursion depth is too high, iteration using a `while` loop might be better. In later modules, we'll see how we can analyze these trade-offs mathematically."

---

### Lecture: Python CS - Object-Oriented Programming (OOP)
**Professor:** [Professor Sora]  
**Transcribed Content:**

"Welcome back. Today, we are transitioning from writing scripts line-by-line to structuring our programs using **Object-Oriented Programming**, or OOP.

In procedural programming, we pass data into functions. In OOP, we bundle data and behaviors together. We do this by defining a **Class**, which serves as a blueprint, and creating **Instances** (or Objects) from that blueprint.

Consider a cookie cutter. The cookie cutter is the **Class**. The actual cookies baked from it are the **Instances**. Each cookie might have different colored icing or sprinkles, but they all share the same shape.

Let's write a simple class in Python:

```python
def __init__(self, name, age):
    self.name = name
    self.age = age
```

[Professor Sora]: In this snippet, `__init__` is a **Dunder Method** (double underscore method), which acts as the constructor in Python. It initializes the object's state when created. Another essential dunder method is `__str__`, which defines the informal or user-friendly string representation of an object.

Let's define our key OOP terms:
- **Class**: A user-defined blueprint or template for creating objects.
- **Instance**: A concrete object created from a class blueprint, holding its own state.
- **Dunder Method**: A special double-underscore method in Python (like `__init__` or `__str__`) that enables built-in behaviors.
- **Inheritance**: The mechanism by which a child class derives attributes and methods from a parent class.
- **Polymorphism**: The ability of different classes to respond to the same method call in unique ways.
- **Encapsulation**: The bundling of data and methods into a single unit while restricting direct access to internal state.

Let's write an inheritance example:

```python
class Student:
    def __init__(self, name):
        self.name = name
    
    def __str__(self):
        return f"Student: {self.name}"

class GraduateStudent(Student):
    def __init__(self, name, thesis_topic):
        super().__init__(name)
        self.thesis_topic = thesis_topic
        
    def __str__(self):
        return f"Graduate Student {self.name} researching {self.thesis_topic}"
```

By inheriting from `Student`, `GraduateStudent` automatically gets all attributes of the parent class, but we can override the `__str__` method to provide specialized behavior. This is a classic example of **Polymorphism** in action!"

---

### Lecture: Python CS - Algorithm Complexity & Big-O
**Professor:** [Professor Sora]  
**Transcribed Content:**

"How do we know if our code is good? Beyond correctness, we need to measure efficiency. We use **Big-O Notation** to express how the running time or space requirement of an algorithm scales with the input size ($n$).

Big-O measures the worst-case scenario. It ignores hardware differences and constant factors, focusing solely on the rate of growth.

Let's look at the standard complexity classes:
- $O(1)$ - **Constant Time**: The execution time does not depend on the input size. For example, looking up a value in a dictionary or accessing a list index.
- $O(n)$ - **Linear Time**: The runtime scales directly with input size. For example, finding an item in an unsorted list by searching sequentially.
- $O(n^2)$ - **Quadratic Time**: The runtime is proportional to the square of the input size. Often occurs with nested loops.
- $O(2^n)$ - **Exponential Time**: The runtime doubles with each addition to the input. We saw this in our naive recursive Fibonacci implementation.

Let's define these key terms:
- **Big-O Notation**: A mathematical notation that describes the limiting behavior of a function when the argument tends towards infinity.
- **Constant Time**: An algorithm whose complexity is independent of the input size, denoted as $O(1)$.
- **Linear Time**: An algorithm whose complexity grows proportionally to the input size, denoted as $O(n)$.
- **Space Complexity**: The amount of working memory an algorithm needs relative to the input size.

When analyzing recursive algorithms, we must also consider **Space Complexity**. Since each recursive call pushes a frame onto the call stack, a recursive algorithm with depth $d$ has at least $O(d)$ space complexity. If $d$ is large, we risk running out of memory. This is why understanding complexity is vital for systems engineering."
