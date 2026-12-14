# Python Calculator

**Authors**: Dr. Gino Baudry (EPFL, gino.baudry[at]epfl.ch), Dr. Paola Paruta (EPFL, paola.paruta[at]epfl.ch), Dr. Edoardo Chiarotti (E4S, edoardo.chiarotti[at]epfl.ch), Agathe Crosnier (EPFL, agathe.crosnier[at]epfl.ch).

## Step by step installation

In order to run PathwayCalc you first need to:

### Step 1: Model database

Get the data from
<a href="https://drive.google.com/drive/u/1/folders/1UrYny7mcWQuBrL6KdOKrfEQEkwU0vV8E" target="_blank"> Google Drive</a> (2050-Calculator's drive)
Extract the dataset in the following folder: _YourWorkspace/database/data_
Go to the google drive EPFL-Calc, there navigate to PathwayCalc/database/ here you find the a zipped data folder.
You need to download it and extract it in your local directory PathwayCalc/\_database with name "data".
Inside you should see the folders csv, xls, datamatrix. The folder datamatrix contains the empty subfolder geoscale.

### Step 2: Virtual environment

The dependencies are in `pyproject.toml`, their exact versions in `uv.lock`. Install [uv](https://docs.astral.sh/uv/), then run this in `backend/`:

```bash
uv sync
```

It creates the environment in `backend/.venv`, with the right Python version. In PyCharm, pick `backend/.venv/bin/python` as the project interpreter.

### Step 3: Configuration

Go to _knime2python/config/_ if you don't see a _config_eu.yml_, copy & paste _config_example.yml_
and rename it as config_eu.yml. Then, in the file you will find 3 paths that you need to change manually to match your local workspace.

#### Regional Configuration

The application uses a centralized configuration file `model_config.json` in the project root to manage regional data settings:
This file is copied to frontend and backend via the root Makefile rule `make install-config`

```json
{
  "MODEL_PRIMARY_REGION": "Vaud",
  "AVAILABLE_REGIONS": ["Vaud", "Switzerland", "EU27"]
}
```

### Step 4: Modern Development Setup (Recommended)

The modern development setup uses the Makefile and supports both `uv` (fast) and traditional Python virtual environments:

#### Quick Start

```bash
# Install dependencies (automatically detects uv or creates .venv)
make install

# Run the development server
make run

# The API will be available at:
# - Backend: http://localhost:8000
# - API Documentation: http://localhost:8000/docs
```

#### Available Commands

```bash
make install    # Install dependencies using uv or pip
make run        # Start development server with auto-reload
make format     # Format code with black
make lint       # Run linting checks
make test       # Run tests
make cleanup    # Clean up lingering processes
```

#### Manual Setup (Alternative)

If you prefer manual setup or are using an IDE like PyCharm:

1. **Install dependencies:**

   ```bash
   uv sync
   ```

2. **Run the server:**
   ```bash
   uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Step 5: Legacy Instructions (PyCharm - Optional)

For users who prefer PyCharm IDE setup, you can follow the traditional virtual environment setup:

1. **Open the project in PyCharm**
2. **Configure Python interpreter** (File > Settings > Project > Python Interpreter)
3. **Create the virtual environment** with `uv sync`
4. **Run the FastAPI application** using uvicorn

**Note:** The modern Makefile approach (Step 4) is recommended as it's simpler and more reliable.

## API Documentation

Once the server is running, you can access:

- **API Documentation**: http://localhost:8000/docs (Swagger UI)
- **Alternative API Docs**: http://localhost:8000/redoc (ReDoc)
- **Health Check**: http://localhost:8000/health

## Region-Specific Data

The application automatically loads data for the region specified in `model_config.json`. Ensure your data directory contains the required pickle files for the selected region:

- `_database/data/datamatrix/` should contain region-specific data files
- Cache will automatically namespace data by region to prevent conflicts

```
http://127.0.0.1:8080/app
```

In the menu on the left, you can change the ambition criteria of each section. The emission pathways should change consequently. Have fun exploring the pathways!
