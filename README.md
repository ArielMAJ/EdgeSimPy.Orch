# EdgeSimPy.Orch

Coordinates a simulation between the services. Part of the [EdgeSimPy web system](https://github.com/ArielMAJ/EdgeSimPy.WEB.Sys).

To start a run it charges it in [ARTA.Credits](https://github.com/ArielMAJ/ARTA.Credits), claims it in the Logger, so it can't start twice, and then sends the links of its files to the simulator. If the simulator refuses it, the credit goes back and the run is saved as failed with the reason.

| Endpoint | What it does |
| --- | --- |
| `/scenarios` | Scenarios of an account |
| `/runs` | Runs of an account |
| `/algorithms`, `/algorithms/{uuid}/versions` | Algorithms of people and their code |
| `GET /algorithms/standard` | The algorithms that come with the system |
| `POST /algorithms/check` | Says what stops some code from running |
| `/{kind}/{uuid}/sharing` | Who can see an algorithm, a scenario or a run |
| `POST /runs/{uuid}/start` | Starts a run |
| `/people`, `/people/{id}/credits` | Search of the accounts and their credits, for admins |

Requests need the `API-KEY` header, and `X-OWNER-ID` with the account the BFF checked. Never expose this service to browsers.

The algorithms that come with the system are in two repositories, and run like the ones of people:

| Catalog | What it has | Commit, in `src/configs/envs.py` | Setting that replaces its address |
| --- | --- | --- | --- |
| [EdgeSimPy.Algorithms.Own](https://github.com/ArielMAJ/EdgeSimPy.Algorithms.Own) | Code written from scratch, such as Ignis | `OWN_ALGORITHMS_COMMIT` | `OWN_ALGORITHMS_URL` |
| [EdgeSimPy.Algorithms.GPL](https://github.com/ArielMAJ/EdgeSimPy.Algorithms.GPL) | Code that started from the one of others, under the GPL-3.0 | `GPL_ALGORITHMS_COMMIT` | `GPL_ALGORITHMS_URL` |

Each one is read from one commit, and people see them in this order. When a catalog fails, the other one is still read. One without a commit isn't used. To try a change before publishing it, serve its folder with `python -m http.server 8101` and set `OWN_ALGORITHMS_URL=http://localhost:8101`.

How the parts fit together: [docs/architecture.md](docs/architecture.md).

## Installation and Setup

### Prerequisites

These can be installed using package managers like `apt`, `brew`, or `choco`. See the respective websites (or Google Search) for installation instructions.

- Python 3.9+ (required; use `pyenv` for managing Python versions);
- pyenv (optional, for managing Python versions);
- Docker Compose (optional, highly recommended, for easily running database locally);
- Poetry (optional, highly recommended, for dependency management);
- Makefile (optional, highly recommended, for simplified commands);
- Git (optional, for version control).

### Steps

See Makefile for a list of available commands and their descriptions. You can also run `make help` or, optionally just `make`, to see the available commands.

These steps assume you have `make` installed. If you don't have it, copy and run the commands in your terminal instead.

1. **Clone the Repository**

   ```bash
   git clone https://github.com/ArielMAJ/ARTA.SSO.git
   cd ARTA.SSO
   ```

2. **Set Up Environment Variables**

   Copy the example environment file and modify it as needed. If you use docker compose for running the database locally, you can keep the default database values. See [this link](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#handle-jwt-tokens) for more information on setting up JWT `SECRET_KEY`.

   ```bash
   cp .env.example .env
   ```

3. **Install Dependencies**

   - Using Poetry:

     ```bash
     make install
     ```

   - Using pip:

     ```bash
     pip install -r requirements.txt
     ```

4. **Database Setup**

   Start the Postgres database using Docker Compose:

   ```bash
   make up-database
   ```

   Run migrations to set up the database:

   ```bash
   make migrate
   ```

5. **Run the Application**

   Start the FastAPI server:

   ```bash
   make run
   ```

   - The FastAPI server will be available at `http://localhost:3000`.
   - API documentation can be accessed at `http://localhost:3000/docs`.

## Testing

Running automated tests:

```bash
make test
```

## Writing your own code

You can use this repository as a template for your own projects. You can start by modifying the existing code or adding new files as needed, using the existing ones as example or reference of how to structure your code. Make sure to try to follow the same folder/file structure and conventions to keep the codebase clean and organized.

---

Pre-commit hooks are set up to run automatically before each commit. They will check for code formatting, linting, and other issues. You can also run them manually with:

```bash
make pre-commit
```

---

For changes to the database, you can follow these steps:

1. Make changes to the database models in `src/database/models`.
2. Make sure new models are imported in `src/database/__init__.py`.
3. Create a new revision:
   ```bash
   make revision
   ```
4. Check the new revision file created in `src/database/alembic/versions` and make sure it reflects the changes you expect.
5. Apply the migration to your database (the database needs to be running and available):
   ```bash
   make migrate
   ```

You can also undo the last migration with:

```bash
make downgrade
```

## Deployment

This template is set up to be easily deployed to Vercel. Vercel provides easy, free, deployment/hosting of web applications and databases. You can also setup the database with a couple click and it should be just a matter of just setting up the environment variables in the Vercel dashboard and deploying the application with a few clicks.

## Contributing

Feel free to contribute to this project. You can open issues for bugs or feature requests, and submit pull requests for improvements or fixes. Make sure to follow the existing code style and conventions. Also, make sure to run the pre-commit hooks before submitting a pull request. If you have any questions, feel free to ask.
