# 🚢 The "Wake Me Up When It's Done" Pipeline: Automated EGY Shipping Data Platform

## 📖 The Story & The Problem
Imagine being a Data Engineer at an Egyptian shipping company. Every single night at 1:00 AM, you are expected to wake up, fetch the daily shipping CSVs, move them to the cloud, clean them up, handle incremental loads, update the database, and refresh the dashboard for the management team before they start their morning coffee. 

**The Problem:** I love my sleep, and manual labor is so 2010.
 
**The Solution:** I built a completely automated, production-ready modern data platform that does all of this while I’m sound asleep. If the server goes down or I close my laptop for a week, the system is smart enough to perform a full historical "Catch-up" and "Backfill" the moment it boots up. 

**The Benefit:** 100% automated data delivery, zero human intervention, and a beautifully refreshed dashboard waiting for the business stakeholders every morning.

---

## 🛠️ Tech Stack (And Why I Chose Them)
Since I am running this entire enterprise-grade architecture locally on my machine without breaking the bank on AWS bills, I selected cost-effective local alternatives that mimic a real-world cloud production environment:

* **Apache Airflow (The Boss):** Orchestrates the entire pipeline. It ensures that data generation happens first, followed immediately by transformations. No overlapping, no guessing.
* **MinIO (The S3 Twin):** Used as our local Data Lake. It behaves exactly like AWS S3 via the boto3 API, storing our raw daily shipping CSV files.
* **dbt Core (The Janitor):** Handles all T (Transformation) in our ELT pipeline. It runs modular SQL queries and handles incremental data loading perfectly.
* **DuckDB (The Pocket Redshift):** Our Data Warehouse. Why DuckDB? Because it’s an embedded, serverless columnar-based database. It gives the blazing-fast analytical query performance of AWS Redshift or Snowflake but runs locally inside a single file.
* **Streamlit (The Face):** A lightweight Python framework used to build the interactive shipping dashboard that reads directly from DuckDB.
* **Docker & Docker Compose (The Cage):** Isolates and runs Airflow and MinIO in separate containers so they don't fight with my local Windows environment.

> 🤖 **Side Note:** As a self-taught professional who loves efficiency, I co-piloted this project with AI. It helped me brainstorm architecture patterns, debug tricky Docker network isolation issues, and optimize my SQL queries. Engineering is about using the best tools available!

```mermaid
graph TD
    subgraph Data Generation & Storage
        A[Python Script: data_generation.py] -->|Generate Daily CSV| B[(MinIO S3 Bucket)]
    end

    subgraph Orchestration
        X[Apache Airflow DAG] -->|1. Triggers Data Gen| A
        X -->|2. Triggers Transformations| C[dbt core]
    end

    subgraph Transformation & Warehouse
        B -->|Read Raw Data| C
        C -->|Clean & Transform| D[(DuckDB: egy_shipping_warehouse.db)]
    end

    subgraph Analytics & Visualization
        D -->|Query Insights| E[Streamlit Dashboard: dashboard.py]
    end

    style X fill:#fad7a0,stroke:#e67e22,stroke-width:2px,color:#000000
    style B fill:#aed6f1,stroke:#3498db,stroke-width:2px,color:#000000
    style D fill:#abebc6,stroke:#2ecc71,stroke-width:2px,color:#000000
    style E fill:#f9ebd2,stroke:#e67e22,stroke-width:2px,color:#000000
```

## 📁 Project Structure (Keeping it clean)
Here is how the project is mapped out (and no, we are not changing any paths because the Bash commands are highly sensitive and we don't want to break the spell):

```text
EGY_ROUTE_A.../
├── dags/                  # Where Airflow keeps the orchestrator DAG
├── logs/                  # Airflow task logs (our troubleshooting goldmine)
├── models/                # The dbt transformation models (SQL cleaning logic)
├── target/                # Automatically generated dbt build artifacts
├── data_generation.py     # Python script that fakes the daily shipping data & uploads to MinIO
├── dashboard.py           # Our beautiful Streamlit dashboard app
├── dbt_project.yml        # Main configuration for our dbt setup
├── profiles.yml           # The bridge connecting dbt to our DuckDB warehouse
├── docker-compose.yml     # The blueprint to spin up Airflow & MinIO with 1 command
└── egy_shipping_warehouse.db # The actual DuckDB database file (Hidden via .gitignore!)
```
## ⚠️ Challenges & Troubleshooting (The Reality of Data Engineering)

Building a pipeline on paper is easy. Building it inside Docker containers while managing concurrent database access is where the fun begins. Here are the real architectural battles I fought and won during this project:

### 1. The Docker Isolation Mystery (MinIO vs. Localhost)
* **The Problem:** My Python script inside the Airflow Docker container kept crashing with connection errors when trying to upload files to MinIO at `localhost:9000`. Airflow was completely blind to MinIO, even though they were running on the same machine!
* **The Realization:** Docker containers are completely isolated islands. To a container, `localhost` means *itself*, not my physical machine. 
* **The Fix:** I bridged the gap by changing the endpoint from `localhost` to `host.docker.internal` (or using the Docker network service name). This allowed the Airflow container to step out of its bubble and talk to MinIO flawlessly.

### 2. The DuckDB Traffic Jam (Conflicting Locks Error)
* **The Problem:** After leaving the project for a while, I booted up Airflow to run a 10-day historical "Catch-up". Suddenly, the `dbt run` tasks started dropping like flies, shouting: `IO Error: Could not set lock on file... Conflicting lock is held`.
* **The Realization:** DuckDB is a beautiful, lightweight, single-file database. However, its simplicity comes with a rule: only ONE process can write to the file at any given millisecond. Because Airflow was aggressively processing multiple days in parallel, `dbt` tried to write to the file while my Streamlit dashboard (or another active task) still held a lock on it.
* **The Fix:** I gracefully resolved this concurrency conflict by ensuring that external dashboard connections were closed during heavy backfilling, and configured Airflow to handle the task sequencing smoothly without stepping on DuckDB's toes.

## 💡 Future Enhancements & Lessons Learned

### Lessons Learned:
* **Infrastructure Isolation:** Docker teaches you the hard way that networking between containers requires strict configuration. Always explicitly map out how your services talk to each other.
* **Choosing the Right Tool:** DuckDB is incredibly fast and perfect for local analytics, but managing concurrent file locks taught me exactly when to scale up to a server-based warehouse (like Postgres or Redshift) in a multi-user corporate environment.

### Next Steps & Future Enhancements:
* **CI/CD Integration:** Introduce GitHub Actions to automatically run `dbt test` every time a new transformation model is pushed.
* **Cloud Migration:** Transition the orchestration from a local Docker setup to AWS managed services (MWAA for Airflow, S3 for MinIO, and Redshift for DuckDB) to make it globally scalable.
* **Data Quality Checks:** Implement robust data validation using `dbt core` tests or Great Expectations to catch bad shipping records before they ever reach the Streamlit dashboard.