# Demo Instructions
## The Culinary Collective — Apple Juice Production Simulation V2

**Schneider Electric Schmoooth Automators Challenge — Deliverable 2**

**Industry:** Smart Manufacturing — Food and Beverage

**Demo Type:** Python Digital Twin with Node-RED HMI

---

## 1. Purpose of the Demonstration

This demonstration presents a simulated apple juice manufacturing facility developed using Python, Flask, and Node-RED.

The prototype models nine interconnected pieces of manufacturing equipment, from apple receiving through bottle filling.

The demonstration allows reviewers to:

- Run a simulated manufacturing process.
- Observe production equipment and material movement.
- Monitor storage tank inventories and production counts.
- View the production process through a Node-RED HMI.
- Verify automated equipment tests and material conservation.
- Understand the foundation for future AI-based fault detection and operator decision support.

The demo operates entirely in software and does not require physical manufacturing equipment.

---

## 2. Software Requirements

The prototype was developed using the following software versions.

| Software | Version | Purpose |
|---|---|---|
| Python | 3.14.2 | Production simulation and backend |
| Flask | 3.1.3 | REST API communication |
| Node.js | 24.22.1 | Node-RED runtime |
| npm | 11.19.1 | JavaScript package management |
| Node-RED | 5.0.9 | Flow-based integration |
| FlowFuse Dashboard | 1.34.0 | HMI visualization |
| Visual Studio Code | Optional | Viewing and editing project files |

The software versions listed represent the team's development environment.

A computer running Windows is recommended for following these instructions. The Python code may also run on other operating systems with compatible dependencies.

### Required Python Dependencies

Install the Python dependencies listed in `requirements.txt`.

The current Flask dependency is:

```text
Flask==3.1.3
```

Node-RED and FlowFuse Dashboard are installed separately through npm.

---

## 3. Project Folder Structure

The demonstration package contains the following components:

```text
deliverable_2_demo/
|
|-- README.md
|-- DEMO_INSTRUCTIONS.md
|-- requirements.txt
|-- main.py
|
|-- config/
|   |-- equipment.json
|
|-- simulation/
|   |-- production_line.py
|   |-- bridge.py
|   |-- equipment/
|
|-- tests/
|
|-- node_red/
|   |-- flows.json
|
|-- evidence/
```

The `simulation` folder contains the manufacturing models and the Flask connection.

The `config` folder contains the simulation's equipment settings.

The `tests` folder contains automated equipment and integration tests.

The `node_red` folder contains the exported HMI flow.

---

## 4. Install Python Dependencies

### Step 1: Open the Demo Folder

Open PowerShell or the integrated terminal in VS Code.

Navigate into the extracted `deliverable_2_demo` directory.

For example:

```powershell
cd "C:\path\to\deliverable_2_demo"
```

Replace the example directory with the actual location of the downloaded or extracted project.

### Step 2: Create a Virtual Environment

Run:

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, the reviewer may use the environment's Python executable directly instead.

### Step 3: Install Requirements

Run:

```powershell
python -m pip install -r requirements.txt
```

After installation, the Python simulation should be ready.

---

## 5. Run the Standalone Python Simulation

Before launching the HMI, reviewers can verify the simulation independently.

From the `deliverable_2_demo` directory, run:

```powershell
python main.py
```

The program initializes the production equipment and runs a short simulation.

The terminal displays information about the production line, including equipment states, material inventories, and processing results.

This standalone execution verifies that the Python simulation can operate without Node-RED.

---

## 6. Start the Flask Simulation Bridge

The Flask bridge runs the simulation and provides a communication interface to Node-RED.

From the `deliverable_2_demo` directory, run:

```powershell
python -m simulation.bridge
```

A successful startup displays output similar to:

```text
Apple Juice V2 Simulation Bridge Started
API: http://127.0.0.1:5000/api/status

Running on http://127.0.0.1:5000
```

Keep this terminal open while running the demonstration.

The bridge provides the following endpoints:

| Method | Endpoint | Function |
|---|---|---|
| GET | `/api/health` | Check that the API is available |
| GET | `/api/status` | Retrieve production and equipment information |
| POST | `/api/start` | Start the simulation |
| POST | `/api/stop` | Stop the simulation |

### Verify API Communication

Open a browser and visit:

http://127.0.0.1:5000/api/status

The browser should display JSON containing the current production-line information.

A successful response confirms that the Flask bridge is running.

The following address can also be used to verify service availability:

http://127.0.0.1:5000/api/health

**Note:** The Flask server is intended for local development and demonstration. It is not configured as a production web service.

---

## 7. Install and Start Node-RED

Node-RED provides the graphical HMI for the simulation.

### Step 1: Install Node-RED

After installing a compatible version of Node.js, open a separate PowerShell terminal and run:

```powershell
npm install -g node-red@5.0.9
```

### Step 2: Start Node-RED

Run:

```powershell
node-red
```

Wait until Node-RED reports that the server is running.

Open the editor in a browser:

http://127.0.0.1:1880

### Step 3: Install FlowFuse Dashboard

If FlowFuse Dashboard is not already installed:

1. Open the Node-RED editor.
2. Click the menu in the upper-right corner.
3. Select **Manage palette**.
4. Select **Install**.
5. Search for `@flowfuse/node-red-dashboard`.
6. Install the compatible dashboard package.

The team's development environment used FlowFuse Dashboard version 1.34.0.

---

## 8. Import the Node-RED HMI

The submission includes a Node-RED flow export.

### Step 1: Import the Flow

1. Open the Node-RED editor.
2. Click the menu in the upper-right corner.
3. Select **Import**.
4. Select the file `node_red/flows.json`.
5. Import the flow into the workspace.

### Step 2: Verify the Flask Connection

Locate the HTTP Request node that retrieves simulation data.

Its configuration should contain:

```text
Method: GET
URL: http://127.0.0.1:5000/api/status
Return: Parsed JSON object
```

The flow should periodically request updated status data.

### Step 3: Deploy the Flow

Click **Deploy** in the upper-right corner.

Ensure the Flask bridge is still running.

### Step 4: Open the HMI

The default FlowFuse Dashboard address is:

http://127.0.0.1:1880/dashboard

If the imported dashboard uses a different base path, use the configured dashboard URL.

The HMI displays a visual representation of the apple juice production process and available live measurements.

---

## 9. Start and Stop Production

Production can be controlled through the Flask API.

Open another PowerShell terminal while Flask is running.

### Start Production

Run:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:5000/api/start"
```

The production controller changes to its running state.

The Python simulation then advances automatically.

### Monitor Production

Visit:

http://127.0.0.1:5000/api/status

Or observe the Node-RED dashboard.

The simulation should show changing equipment information and material inventories as the process advances.

### Stop Production

Run:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:5000/api/stop"
```

The simulation stops advancing.

The current production inventory remains available in the controller.

---

## 10. Demonstration Scenarios

### Scenario A — Normal Manufacturing Operation

**Objective:** Demonstrate material processing through the manufacturing line.

Procedure:

1. Start the Flask bridge.
2. Open the Node-RED HMI.
3. Start production through the API.
4. Observe the equipment states and material inventories.
5. Inspect production-line changes as simulated time advances.

Expected behavior:

- Apples are supplied to the washer.
- Washed apples proceed to crushing.
- Mash is processed by the press.
- Extracted juice enters raw juice storage.
- Juice proceeds through filtration and simulated thermal treatment.
- Qualified juice reaches the processed juice tank.
- Bottling begins once the configured filling requirements are satisfied.

### Scenario B — Bottle Filling and Quality Tracking

**Objective:** Demonstrate the filling system's acceptance and rejection logic.

The bottle filler tracks completed bottles and classifies fill results according to the configured filling tolerance.

The default configuration uses:

- Bottle target volume: 500 mL
- Filling rate: 30 bottles per minute
- Filling tolerance: ±5 mL
- Minimum processed-tank filling level: 5%

The processed juice tank must reach its configured filling threshold before normal filling can begin.

Reviewers can verify filling behavior by running the dedicated filler integration tests described below.

### Scenario C — Material Conservation

**Objective:** Verify that the simulation accounts for material entering and leaving each stage.

The model tracks:

- Incoming apples
- Intermediate inventories
- Raw and processed juice
- Processing losses
- Removed solids
- Diverted juice
- Accepted bottled juice
- Rejected bottled juice

The automated material-balance test compares initial material mass against the total mass accounted for by the simulation.

Successful validation indicates that material conservation is maintained within the tested model scenarios.

---

## 11. Run Automated Tests

From the `deliverable_2_demo` directory, execute:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

The current validated simulation includes 60 automated tests.

Expected summary:

```text
Ran 60 tests

OK
```

Tests cover:

- Individual equipment processing
- Equipment capacity restrictions
- Invalid input handling
- Production integration
- Raw and processed tank operations
- Pasteurization qualification and diversion
- Bottle filling and rejection behavior
- Material conservation

### Run Specific Integration Tests

For the bottle filling system:

```powershell
python -m unittest discover -s tests -p "test_filler_integration.py" -v
```

For production mass conservation:

```powershell
python -m unittest discover -s tests -p "test_production_mass_balance.py" -v
```

---

## 12. Current Limitations

This demonstration is a preliminary software prototype.

The manufacturing equipment models use simplified mathematical assumptions rather than calibrated physical-equipment measurements.

The pasteurization component represents conceptual thermal processing and does not establish compliance with industrial food-safety standards.

The Node-RED HMI provides production visualization, but some graphical animations are illustrative rather than directly driven by individual equipment flow measurements.

The current prototype does not yet include a completed AI fault-prediction model, automatic fault recommendations, or the full operator decision workflow.

These features are planned for subsequent development.

---

## 13. Planned AI Integration

The next phase of the project will use time-series production data to identify potential equipment faults and generate recommendations.

The planned architecture is:

```text
Python Production Simulation
             |
             v
   Flask Communication API
             |
             v
   Time-Series Data Collection
             |
             v
   AI Fault Detection Model
             |
             v
   Fault Recommendation
             |
             v
       Node-RED HMI
             |
             v
       Operator Decision
             |
             v
   Validated Python Control Action
```

The AI system will be used for decision support rather than independently overriding safety-related equipment restrictions.

---

## 14. Troubleshooting

### Flask API Not Available

Verify that the Flask bridge is running:

```powershell
python -m simulation.bridge
```

Check that port 5000 is not occupied by another process.

### Node-RED Dashboard Not Displaying Data

Verify that:

- Flask is running.
- The `/api/status` endpoint returns JSON.
- The Node-RED HTTP Request node uses the correct address.
- The Node-RED flow has been deployed.
- FlowFuse Dashboard is installed.
- The dashboard is using its configured URL.

### Python Import Errors

Ensure commands are executed from the `deliverable_2_demo` directory.

### Missing Python Packages

Run:

```powershell
python -m pip install -r requirements.txt
```

### Simulation Appears Slow

The current Flask bridge advances the simulation approximately once per real-world second while production is running.

Some equipment processes and tank accumulation may therefore require additional time before downstream production becomes visible.

This is expected behavior under the current demonstration settings.

---

## 15. Closing the Demonstration

To stop the demonstration:

1. Send the `/api/stop` command if production is running.
2. Press `Ctrl + C` in the Flask terminal.
3. Press `Ctrl + C` in the Node-RED terminal.

The demonstration does not require access to physical industrial equipment or EAE.

---

**The Culinary Collective**  
*Schneider Electric Schmoooth Automators Challenge — Deliverable 2*