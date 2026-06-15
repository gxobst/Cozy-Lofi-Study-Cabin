# Distributed Systems & SRE Operations

## System Architecture Training Manual

---

### Lecture: Cloud - Distributed Systems & Caching
**Architect:** [Architect Ben]  
**Transcribed Content:**

"Welcome to systems engineering core training. Today, we are discussing latency, high availability, and **Caching Patterns**. 

In high-scale systems, the database is almost always the bottleneck. To protect the database and reduce read latency, we insert a caching layer (like Redis or Memcached) in front of it. How we sync data between the cache and the database is critical. There are two primary caching patterns you must know:

1. **Write-Through Cache**: Under this pattern, the application writes data to the cache first. The cache then synchronously writes the data to the database before confirming success to the application. This ensures data consistency but adds write latency because we perform two sequential writes.
2. **Write-Back Cache**: In this pattern, the application writes to the cache, which immediately returns success. The cache then asynchronously writes the data to the database in the background. This provides high write throughput and low latency, but introduces a risk of data loss if the cache server crashes before the background write completes.

Let's review our terms:
- **Write-Through Cache**: A caching pattern where data is written to the cache and the database synchronously.
- **Write-Back Cache**: A caching pattern where data is written to the cache immediately, and dirty blocks are written to the database asynchronously.
- **Cache Hit**: A state where the requested data is successfully found in the cache.
- **Cache Miss**: A state where the requested data is not found in the cache, requiring a database query.

[Architect Ben]: Remember, caching is a trade-off between consistency and latency. Choose Write-Through if consistency is paramount (e.g., banking systems). Choose Write-Back if write speed is critical (e.g., IoT data streams)."

---

### Lecture: Cloud - Auto-Scaling & Resiliency
**Architect:** [Architect Ben]  
**Transcribed Content:**

"Let's move on to scaling. In the cloud, we don't buy bigger servers (vertical scaling); we add more identical servers (horizontal scaling). To automate this, we configure **Horizontal Auto-Scaling**.

Auto-scaling triggers are based on resource metrics:
- **CPU Utilization**: Scaling out if average CPU usage exceeds 70% for a sustained period.
- **Memory Consumption**: Scaling out if RAM usage reaches critical thresholds.
- **Request Count**: Scaling out based on the volume of incoming HTTP requests per second.

Let's define the core resiliency terms:
- **Horizontal Scaling**: Adding more nodes or instances to a pool to distribute load.
- **Vertical Scaling**: Increasing the CPU, RAM, or disk capacity of an existing single server.
- **Scale Out**: The process of adding more server instances to handle increased load.
- **Scale In**: The process of removing server instances when demand decreases.
- **Cool-Down Period**: The time interval after a scaling action during which no further scaling actions are allowed, preventing oscillations.

[Architect Ben]: A common mistake is not configuring a cool-down period. If you scale out and immediately evaluate metrics again before the new instances are fully booted and handling requests, you will trigger another scale-out action. This causes 'thrashing' or unnecessary scaling costs."

---

### Lecture: Cloud - Cascading Failures & Runbooks
**Architect:** [Architect Ben]  
**Transcribed Content:**

"Now, let's talk about SRE's worst nightmare: **Cascading Failures**. A cascading failure is a failure that grows over time due to positive feedback loops.

Consider a cluster of 3 web servers sharing a connection pool to a relational database. If 1 server crashes due to a localized issue, the load balancer shifts all traffic to the remaining 2 servers. Their CPU usage spikes, and they exhaust their database connection pools. This leads to **Connection Pool Exhaustion**, causing them to crash as well, taking the entire system down.

To prevent this, we use the **Circuit Breaker Pattern**. A circuit breaker monitors for failures. If the failure rate of a dependent service crosses a threshold, the circuit breaker trips (opens), immediately returning a fallback error without calling the failing service. This gives the downstream service time to recover.

Let's define our failure-prevention terms:
- **Cascading Failure**: A failure in a system of interconnected parts where the failure of one part triggers the failure of successive parts.
- **Connection Pool Exhaustion**: A state where all database connections are in use, causing incoming requests to block or fail.
- **Circuit Breaker Pattern**: A design pattern used to detect failures and encapsulate the logic of preventing a failure from cascading.
- **Graceful Degradation**: The ability of a system to maintain limited functionality when some components have failed.

[Architect Ben]: Our runbook for pool exhaustion is simple: trip the circuit breaker, throttle non-essential traffic (graceful degradation), and scale out the database replicas if reads are the bottleneck. Never let clients retry indefinitely without exponential backoff!"
