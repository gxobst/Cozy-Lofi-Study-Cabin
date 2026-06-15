# MIT CS 6.100L: Introduction to Computer Science and Programming in Python
## Course Lecture Transcripts (Synthetic Study Guide)

---

### Lecture 1: Recursion & Mathematical Induction
**Professor:** Ana Bell  
**Transcribed Content:**

"Welcome back, everyone. Today we are going to dive into one of the most elegant and powerful programming techniques: **Recursion**. 

Many people find recursion intimidating at first because it feels circular. A function calls itself? Isn't that an infinite loop? But as we will see today, when designed correctly, recursion is just a way to solve a large problem by breaking it down into smaller instances of the *exact same* problem.

This matches a mathematical proof technique called **Mathematical Induction**. Let's review: in induction, we prove a base case is true (usually for $n = 1$ or $n = 0$), and then we prove that if it holds for some step $k$, it must hold for step $k+1$. Recursion works in the same direction but backward: to solve for $n$, we assume we can solve for $n-1$, and then we build the solution for $n$ from the solution of $n-1$.

Every recursive algorithm must have two key parts:
1. **The Base Case**: This is the simplest possible input for which the answer is known immediately, without any further recursive calls. It is what stops the recursion. If you do not have a base case, or if your recursive step never reaches it, you will get an infinite recursion, leading to a `RecursionError: maximum recursion depth exceeded` in Python. We call this a **Stack Overflow**.
2. **The Recursive Step**: This is where the function calls itself, but with a *smaller* or *reduced* input, moving closer to the base case.

Let's look at the classic example: the **Factorial** function, denoted as $n!$.
Mathematically:
- Base case: $0! = 1$
- Recursive step: $n! = n \times (n-1)!$ for $n > 0$

Here is how we write this in Python:

```python
def factorial(n):
    # Base case
    if n == 0:
        return 1
    # Recursive step
    else:
        return n * factorial(n - 1)
```

Let's trace what happens when we call `factorial(3)` in Python's memory:
- The interpreter creates a **Stack Frame** (or activation record) for `factorial(3)`. In this frame, the local variable `n` is bound to `3`. The function checks if `n == 0`. It's not, so it enters the `else` clause. It must evaluate `3 * factorial(2)`.
- Before it can multiply by `3`, it must evaluate the function call `factorial(2)`. This pauses the frame for `factorial(3)` and pushes a new frame for `factorial(2)` onto the **Call Stack**.
- In the new frame, `n` is `2`. Again, it's not `0`, so it must compute `2 * factorial(1)`. It pushes another frame for `factorial(1)`.
- In the frame for `factorial(1)`, it must compute `1 * factorial(0)`. It pushes `factorial(0)`.
- Finally, in the frame for `factorial(0)`, `n == 0` is `True`. It returns `1`.
- Now, the call stack begins to unwind. The frame for `factorial(0)` is popped off, and its return value `1` is sent back to the frame for `factorial(1)`.
- `factorial(1)` computes `1 * 1 = 1` and returns it.
- `factorial(2)` receives `1`, computes `2 * 1 = 2` and returns it.
- `factorial(3)` receives `2`, computes `3 * 2 = 6` and returns it.
- The stack is now empty, and the output is `6`.

**Student Question:** Professor, how is this different from using a `while` loop?
**Professor:** Great question! A `while` loop is **iterative**. Iteration uses a loop control variable and updates it in a single stack frame. Recursion uses multiple stack frames, which consumes memory proportional to the depth of the recursion. However, recursion is often much cleaner for problems that are naturally recursive, like traversing trees or folders on a disk.

Let's consider another example: **Fibonacci Numbers**.
- Base cases: `fib(0) = 0`, `fib(1) = 1`
- Recursive step: `fib(n) = fib(n - 1) + fib(n - 2)`

```python
def fib(n):
    if n == 0:
        return 0
    elif n == 1:
        return 1
    else:
        return fib(n - 1) + fib(n - 2)
```

Notice that for Fibonacci, we make *two* recursive calls in a single step. This is called **Tree Recursion**. While elegant, this specific implementation is highly inefficient because it recomputes the same values over and over. For instance, to compute `fib(5)`, it computes `fib(4)` and `fib(3)`. But computing `fib(4)` also computes `fib(3)` and `fib(2)`. This results in an exponential time complexity of $O(2^n)$! In later lectures, we will learn how to optimize this using memoization."

---

### Lecture 2: Object-Oriented Programming (OOP)
**Professor:** Ana Bell  
**Transcribed Content:**

"Today we are moving from procedural programming to **Object-Oriented Programming** or OOP. 

So far, we've used built-in types like lists, dictionaries, integers, and floats. But what if we want to represent a complex entity in our system, like a student, a bank account, or a chess game? In Python, we can create our own custom data types using the keyword `class`.

A **Class** is a blueprint or template. An **Instance** (or Object) is a concrete realization of that blueprint. Think of a class as a cookie cutter, and the instances as the cookies themselves.

Let's write a simple class in Python:

```python
class Student:
    # Class variable
    school = "MIT"

    # Constructor method
    def __init__(self, name, age):
        # Instance variables
        self.name = name
        self.age = age
        self.study_hours = 0

    # Instance method
    def study(self, hours):
        self.study_hours += hours
        print(f"{self.name} studied for {hours} hours. Total: {self.study_hours}!")
```

Let's unpack this syntax:
1. `class Student:`: Declares a new type named `Student`. By convention, class names in Python use CamelCase.
2. `school = "MIT"`: This is a **Class Variable**. It is shared among all instances of this class. If we change it, it changes for everyone.
3. `def __init__(self, name, age):`: This is the **Constructor** (or initializer). Python calls this method automatically when we create a new object. The first parameter, `self`, is a reference to the specific instance being created. It is how Python routes variable lookups to individual objects.
4. `self.name` and `self.age`: These are **Instance Variables**. They are unique to each instance.
5. `def study(self, hours):`: This is an **Instance Method**. It defines the behavior that instances of the class can perform.

To use this class:

```python
s1 = Student("Alice", 20)
s2 = Student("Bob", 21)

s1.study(3) # Prints: Alice studied for 3 hours. Total: 3!
print(s2.school) # Prints: MIT
```

Now, let's discuss the three core pillars of Object-Oriented Programming:
- **Encapsulation**: This is the bundling of data and the methods that operate on that data into a single unit (the class). It also refers to hiding the internal state of an object from the outside world. In Python, we don't have strict private access modifiers like Java, but we use a single underscore `_variable` as a convention to mark a variable as internal/protected, and a double underscore `__variable` to trigger name mangling, making it harder to access from outside.
- **Inheritance**: This allows a new class (a subclass or child class) to inherit attributes and methods from an existing class (a superclass or parent class). This promotes code reuse. For example, we could have a class `MITStudent` that inherits from `Student` and overrides or extends its behaviors.
- **Polymorphism**: This means 'many forms'. It allows different classes to define methods with the same name but different behaviors. For instance, if we have a `Student` class and a `Teacher` class, both might have a `work()` method. If we iterate over a list containing both students and teachers, we can call `.work()` on each object without knowing its specific type beforehand. Python will dynamically dispatch the correct method based on the object's class at runtime. This is also called **Duck Typing**: 'If it walks like a duck and quacks like a duck, it's a duck!'"

---

### Lecture 3: List Comprehensions & Generator Expressions
**Professor:** Ana Bell  
**Transcribed Content:**

"Welcome back. Today we are going to look at some of Python's most beloved syntactic features: **List Comprehensions** and **Generator Expressions**.

In Python, we frequently need to transform or filter elements in an iterable (like a list) and collect the results into a new list. In many languages, you would write a multi-line `for` loop to achieve this. But Python provides a concise, highly readable syntax that combines the map and filter patterns into a single line.

Let's look at the basic syntax of a list comprehension:
`new_list = [expression for item in iterable if condition]`

Let's compare this to a standard `for` loop. Suppose we want to square all even numbers between 0 and 9:

```python
# The traditional way:
evens_squared = []
for x in range(10):
    if x % 2 == 0:
        evens_squared.append(x**2)

# The list comprehension way:
evens_squared_comp = [x**2 for x in range(10) if x % 2 == 0]
```

These two snippets do the exact same thing, but the list comprehension is more declarative. It tells Python *what* list to construct rather than *how* to append elements step-by-step. Under the hood, Python optimizes list comprehensions to run faster than standard append loops because the byte-code doesn't have to look up the `.append` method on every iteration!

**Student Question:** Can we nest list comprehensions?
**Professor:** Yes, you can, but be careful! Readability is Python's guiding light. If a list comprehension is too complex, it's better to use a regular loop. For example, flattening a matrix can be done like this:
`flat = [val for row in matrix for val in row]`
It reads like nested loops: `for row in matrix` followed by `for val in row`.

Now, what if the list we are creating is huge? Say, a million numbers.
If we use a list comprehension:
`huge_list = [x**2 for x in range(1000000)]`
Python will immediately compute all one million squares and store them in memory. This consumes a significant amount of RAM.

If we only need to iterate over these numbers once and don't need to index into the list, we can use a **Generator Expression** instead. The syntax is identical, but we use parentheses `()` instead of square brackets `[]`:

`huge_gen = (x**2 for x in range(1000000))`

A generator expression doesn't compute anything upfront. It returns a **Generator Object**, which is a type of iterator. It uses **Lazy Evaluation** — it only computes the next value when we explicitly ask for it, typically inside a loop or by calling `next()`. This consumes almost zero memory because it only stores the current state and the instructions to generate the next item!

Let's see the difference in memory consumption:

```python
import sys

huge_list = [x**2 for x in range(100000)]
huge_gen = (x**2 for x in range(100000))

print(sys.getsizeof(huge_list)) # Out: ~824456 bytes
print(sys.getsizeof(huge_gen))  # Out: ~112 bytes
```

As you can see, the generator is tiny regardless of the range size! This is incredibly powerful for writing memory-efficient data processing pipelines in Python."
