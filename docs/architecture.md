# Architecture

From the outside to the inside, in the levels of the [C4 model](https://c4model.com). A change that makes one of these
diagrams wrong also changes the diagram, in the same pull request.

This is one part of EdgeSimPy.WEB. The whole system is in [EdgeSimPy.WEB.Sys](https://github.com/ArielMAJ/EdgeSimPy.WEB.Sys/blob/main/docs/architecture.md).

## 1. Context

```mermaid
flowchart LR
    bff["BFF"] -->|"what an account asks"| orch["Orch<br/><i>FastAPI, this repository</i>"]
    orch -->|"scenarios, runs, algorithms, limits"| logger["Logger"]
    orch -->|"charge and give back, with the key of EdgeSimPy"| credits["ARTA.Credits"]
    orch -->|"check and run"| api["API, the simulator"]
    orch -->|"algorithms that come with the system"| catalogs["EdgeSimPy.Algorithms.Own and .GPL<br/><i>one commit of each, on GitHub</i>"]
```

It keeps nothing. It knows the order of the steps, and what to undo when one of them fails.

## 2. Components

```mermaid
flowchart TD
    request(["Request of the BFF"]) --> dependencies["dependencies, rate_limits<br/><i>key, account, requests per minute</i>"]
    dependencies --> entrypoints["entrypoints<br/><i>scenarios, algorithms, sharing, accounts, admin</i>"]
    dependencies --> runs["entrypoints/runs"]
    runs --> service["RunService<br/><i>creates and starts runs</i>"]
    entrypoints --> clients["clients, HttpService<br/><i>one for each service</i>"]
    entrypoints --> standard["StandardService<br/><i>every 5 minutes, tells what is new</i>"]
    standard --> catalogs["CatalogService<br/><i>reads each catalog once</i>"]
    standard --> clients
    catalogs --> github["GitHub"]
    service --> clients
    clients --> logger["Logger"]
    clients --> credits["ARTA.Credits"]
    clients --> api["API"]
```

## 3. How a run starts

```mermaid
sequenceDiagram
    participant BFF
    participant Orch
    participant Credits as ARTA.Credits
    participant Logger
    participant API
    BFF->>Orch: start this run
    Orch->>Logger: the code of its algorithm
    Orch->>Credits: charge one credit
    Orch->>Logger: claim it, so that it only starts once
    alt somebody already started it, or a limit was reached
        Orch->>Credits: give the credit back
        Orch-->>BFF: why it didn't start
    else
        Orch->>API: run it
        alt the simulator surely didn't get it
            Orch->>Credits: give the credit back
            Orch->>Logger: it failed, and why
        end
        Orch-->>BFF: how the run is
    end
```

When it isn't certain that the simulator got the run, such as after a timeout, nothing is undone: the simulator tells the
Logger how it ends. Charging and giving back can be repeated without counting twice.

## 4. From a change to production

```mermaid
flowchart LR
    branch["Branch"] -->|"pull request, tests"| dev
    dev -->|"release pull request, tests with the whole system"| main
    main --> vercel["Vercel"]
    main --> tag["Tag and GitHub release"]
```
