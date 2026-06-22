# FinSync: AI-Based Cloud Cost Leak Detector and FinOps Intelligence Platform

## Overview

FinSync is an AI-powered Cloud Cost Leak Detector and FinOps Intelligence Platform designed to identify inefficient cloud resource utilization, estimate financial leakage, assess operational risk, and generate actionable optimization recommendations.

The platform applies FinOps principles to transform cloud infrastructure utilization data into meaningful business intelligence through analytics, machine learning, interactive dashboards, and AI-powered recommendations.

Developed using Python, Streamlit, Scikit-Learn, Plotly, and LM Studio, FinSync provides organizations with visibility into cloud spending patterns and enables data-driven cloud cost optimization.

---

## Key Features

* Secure user authentication
* Cloud utilization dataset upload and processing
* Executive summary dashboard
* Financial impact analysis
* Waste classification engine
* Operational risk assessment
* Resource utilization analysis
* Detection pipeline explainability
* AI-powered recommendation engine
* FinOps chatbot assistant
* Raw virtual machine explorer
* Interactive visual dashboards
* Cost leakage estimation and savings analysis

---

## Technology Stack

### Frontend

* Streamlit

### Backend

* Python

### Data Analytics

* Pandas
* NumPy

### Machine Learning

* Scikit-Learn
* Joblib

### Visualization

* Plotly
* Matplotlib

### Artificial Intelligence

* LM Studio
* Local Large Language Model (LLM)

### Data Source

* CSV-based Cloud Utilization Datasets

---

## Project Architecture

```text
Cloud Dataset Upload
          │
          ▼
Data Preprocessing
          │
          ▼
Resource Utilization Analysis
          │
          ▼
Waste Detection
          │
          ▼
Risk Assessment
          │
          ▼
Financial Impact Estimation
          │
          ▼
AI Recommendation Generation
          │
          ▼
Interactive Dashboards
```

---

## Project Structure

```text
Cloud Cost Optimizer/
│
├── Login.py
├── pipeline.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── pages/
├── assets/
├── data/
├── finsync_data/
├── models/
├── outputs/
└── utils/
```

---

## Installation

### Clone the Repository

```bash
git clone https://github.com/aishikamitra/FinSync.git

cd FinSync
```

### Create a Virtual Environment

```bash
python -m venv cloudenv
```

### Activate the Environment

#### Windows

```bash
cloudenv\Scripts\activate
```

#### Linux / macOS

```bash
source cloudenv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

---

## LM Studio Setup

FinSync uses a locally hosted Large Language Model (LLM) through LM Studio for AI-powered recommendations and chatbot functionality.

### Install LM Studio

Download and install LM Studio from:

https://lmstudio.ai

### Configure a Model

1. Open LM Studio.
2. Download a compatible instruction-tuned model.
3. Load the model into memory.
4. Open the Developer tab.
5. Start the Local Server.

### Default Endpoint

FinSync communicates with the LM Studio local API server:

```text
http://localhost:1234/v1
```

Ensure that the server is running before launching FinSync.

### AI Features Powered by LM Studio

* FinOps chatbot assistance
* Optimization recommendations
* Cost-saving suggestions
* Resource utilization insights
* Context-aware cloud guidance

### Important Note

If LM Studio is not running, the dashboard and analytics modules will continue to function, but AI-powered recommendations and chatbot features may not be available.

---

## Running the Application

Start LM Studio and its local server first.

Then launch FinSync:

```bash
streamlit run Login.py
```

The application will open in your default web browser.

---

## Dashboard Modules

### Authentication System

Secure login interface for accessing the platform.

### Executive Summary

Provides a high-level overview of cloud expenditure, resource health, and optimization opportunities.

### Financial Impact Analysis

Estimates cloud cost leakage and identifies potential savings.

### Waste Classification

Categorizes resources based on utilization patterns and inefficiencies.

### Risk Analysis

Evaluates operational and financial risks associated with inefficient resources.

### Resource Analysis

Provides regional and instance-level visibility into cloud infrastructure.

### Detection Pipeline Explainability

Explains how the platform detects inefficient cloud resources.

### AI Recommendation Engine

Generates actionable optimization recommendations using a local LLM.

### Raw Resource Explorer

Displays detailed information about analyzed cloud resources.

---

## Business Benefits

FinSync helps organizations:

* Improve cloud cost transparency
* Reduce unnecessary cloud expenditure
* Strengthen FinOps governance
* Improve resource efficiency
* Detect cloud cost leakage
* Support data-driven decision making
* Enhance financial accountability

---

## Future Enhancements

* AWS integration
* Microsoft Azure integration
* Google Cloud Platform integration
* Real-time cloud monitoring
* Predictive cost forecasting
* Advanced anomaly detection
* Multi-cloud support
* Automated remediation actions
* Enterprise reporting capabilities

---

## Author

**Aishika Mitra**

B.Tech Computer Science and Engineering

Kalinga Institute of Industrial Technology (KIIT)

---

## Acknowledgement

Developed during an internship at TCG Lifesciences Pvt. Ltd.

The project demonstrates the practical application of FinOps principles, cloud analytics, machine learning, and local AI integration to support intelligent cloud cost optimization.
