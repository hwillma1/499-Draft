# The Culinary Collective
## Apple Juice Production Line — Digital Twin Prototype

**Sponsor:** Schneider Electric  
**Challenge:** Schmoooth Automators Challenge  
**Course:** CECS 499 — Senior Capstone  
**Team Members:** David Rayle, Hailey Willmarth, Nyja Casey  
**Deliverable:** Final Prototype Documentation

## 1. Project Overview

The Culinary Collective developed a digital twin prototype of an automated apple juice manufacturing facility. The project explores how industrial automation, process monitoring, data analysis, and visualization can support manufacturing efficiency, reduce production waste, and identify abnormal equipment conditions.

The prototype uses Python to simulate manufacturing equipment, Flask to facilitate communication through a REST API, and Node-RED to provide an interactive Human-Machine Interface (HMI).

The simulation represents nine interconnected manufacturing components:

| Equipment ID | Equipment |
|---|---|
| RC-01 | Apple Receiving |
| WS-01 | Apple Washer |
| CR-01 | Apple Crusher |
| PR-01 | Juice Press |
| TK-01 | Raw Juice Tank |
| FL-01 | Juice Filter |
| HX-01 | Pasteurizer |
| TK-02 | Processed Juice Tank |
| FM-01 | Bottle Filling Machine |

## 2. Prototype Functionality

The prototype supports:

- Simulation of interconnected manufacturing equipment.
- Monitoring of equipment states and material inventories.
- Visualization of the apple juice production process.
- Tracking of completed, accepted, and rejected bottles.
- Simulation of abnormal operating conditions.
- Fault injection and clearing through the Flask API.
- API access to AI predictions and evaluation information.
- Automated testing of equipment behavior and material conservation.

The prototype operates within a simulated environment and does not require physical manufacturing equipment.

## 3. Software and System Requirements

The following versions are documented in the project's development environment:

| Software | Version | Purpose |
|---|---|---|
| Python | 3.14.2 | Manufacturing simulation |
| Flask | 3.1.3 | REST API communication |
| Node.js | 24.22.1 | Node-RED runtime |
| npm | 11.19.1 | Package management |
| Node-RED | 5.0.9 | System integration |
| FlowFuse Dashboard | 1.34.0 | HMI visualization |
| Visual Studio Code | Optional | Development environment |

A computer with terminal access, a web browser, and sufficient storage to install the required dependencies is necessary.

Windows is recommended for the included batch scripts. Other operating systems may require manual startup.

GitHub repository access is required to obtain the project files while the repository remains private.

Python dependencies are listed in:

[requirements.txt](deliverable_2_demo/requirements.txt)

JavaScript dependencies are listed in:

[package.json](deliverable_2_demo/package.json)

## 4. Installation and Setup

Download or clone the repository and open a terminal in the project directory.

Navigate to the prototype folder:

```bash
cd deliverable_2_demo
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

For macOS or Linux:

```bash
source .venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Install Node-RED:

```bash
npm install -g node-red@5.0.9
```

Install the FlowFuse Dashboard package through the Node-RED palette manager:

```text
@flowfuse/node-red-dashboard
```

The documented dashboard version is 1.34.0.

## 5. Running the Prototype

### Step 1: Run the Standalone Simulation

From the `deliverable_2_demo` directory:

```bash
python main.py
```

The terminal should display equipment states, material inventories, and simulation results.

### Step 2: Start the Flask Bridge

Run:

```bash
python -m simulation.bridge
```

Keep this terminal open while using the prototype.

Verify that the Flask API is available by opening:

- Health check: http://127.0.0.1:5000/api/health
- Simulation status: http://127.0.0.1:5000/api/status

A successful JSON response indicates that the API is available.

### Step 3: Start Node-RED

Open a separate terminal and run:

```bash
node-red
```

Open the Node-RED editor:

http://127.0.0.1:1880

Import the flow located at:

[Node-RED Flow](deliverable_2_demo/node_red/flows.json)

Verify that the HTTP Request node communicates with the Flask status endpoint:

```text
http://127.0.0.1:5000/api/status
```

Click Deploy.

### Step 4: Open the Dashboard

Open:

http://127.0.0.1:1880/dashboard

If the imported flow uses a different dashboard path, use the configured URL.

The dashboard should display the simulated production line, equipment information, tank inventories, and production counters.

### Step 5: Start Production

Example API input:

```bash
curl -X POST http://127.0.0.1:5000/api/start
```

Expected output: The simulation enters its running state, and equipment information and production measurements update as simulated time advances.

To stop production:

```bash
curl -X POST http://127.0.0.1:5000/api/stop
```

## 6. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Verify API availability |
| GET | `/api/status` | Retrieve simulation status |
| POST | `/api/start` | Start production |
| POST | `/api/stop` | Stop production |
| POST | `/api/fault/inject` | Introduce a simulated fault |
| POST | `/api/fault/clear` | Clear a simulated fault |
| GET | `/api/ai/predictions` | Retrieve AI prediction information |
| GET | `/api/ai/evaluation` | Retrieve AI evaluation information |

The Flask API is intended for local development and demonstration rather than production deployment.

## 7. Data Sources

Schneider Electric did not provide an existing manufacturing dataset. Consequently, the team generated synthetic data based on research into apple juice manufacturing, equipment behavior, and production conditions.

The simulation also generates equipment and production measurements as the manufacturing process advances.

Available datasets include:

- [Simulation Data](deliverable_2_demo/data/simulation_data.csv)
- [AI Training Data](deliverable_2_demo/data/ai_training_data.csv)

Equipment configurations are available in:

[Equipment Configuration](deliverable_2_demo/config/equipment.json)

The data represents simulated manufacturing conditions rather than measurements collected from a physical industrial facility.

## 8. Testing and Verification

From the `deliverable_2_demo` directory, run:

```bash
python -m unittest discover -s tests -v
```

The automated tests evaluate equipment behavior, processing restrictions, bottle filling, equipment integration, and material conservation.

Successful execution should report passing tests without errors or failures.

Additional verification should include:

- Confirming that the Flask API responds successfully.
- Confirming that Node-RED retrieves simulation data.
- Observing changes in equipment states and production measurements.
- Verifying that production can be started and stopped.
- Evaluating fault detection and prediction functionality.

## 9. Known Issues and Limitations

- The prototype operates independently of EcoStruxure Automation Expert (EAE).
- Synthetic data may not fully represent actual manufacturing conditions.
- Equipment behavior relies on simplified simulation assumptions.
- The production line ends at bottle filling and does not include automated capping, labeling, or final packaging.
- The prototype focuses on a single beverage product.
- AI-based fault detection and recommendations require further validation using representative manufacturing data.
- Some equipment animations may not fully correspond to individual material-flow measurements.
- The simulation has not undergone formal industrial or food safety validation.

Future development should prioritize EAE integration, real-world data validation, performance benchmarking, expanded manufacturing coverage, and operator decision support.

## 10. Additional Documentation

Existing project documentation has been preserved for reference:

- [Original Prototype README](deliverable_2_demo/README.md)
- [Detailed Demonstration Instructions](deliverable_2_demo/DEMO_INSTRUCTIONS.md)
- [Prototype Directory](deliverable_2_demo/)

This root-level README provides a consolidated entry point for understanding, configuring, running, and evaluating the prototype without replacing previous deliverable documentation.
