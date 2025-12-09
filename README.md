# Agentic Knowledge Graph Construction

Let AI agents build your knowledge graph through conversation.

![Architecture](diagrams/03-four-agent-architecture.svg)

## What is this?

A system of 4 AI agents that collaboratively construct a Neo4j knowledge graph:

1. **User Intent Agent** - Understands what you want to build
2. **File Selection Agent** - Identifies relevant data sources
3. **Schema Design Agent** - Designs nodes and relationships
4. **Graph Builder** - Executes the construction

Instead of manually designing schemas and writing import scripts, you have a conversation with agents who do it for you.

## Quick Start

```bash
# Clone
git clone https://github.com/yourusername/expertise-kg.git
cd expertise-kg

# Install
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your OpenAI API key and Neo4j credentials

# Run
python run_pipeline.py
```

## Project Structure

```
expertise-kg/
├── run_pipeline.py          # Main orchestrator (start here)
├── agents/
│   ├── user_intent_agent.py     # Agent 1: Goal definition
│   ├── file_selection_agent.py  # Agent 2: Data selection
│   ├── schema_proposal_agent.py # Agent 3: Schema design
│   └── graph_builder.py         # Agent 4: Graph construction
├── tools/
│   └── helpers.py               # Shared utilities
├── config/
│   └── settings.py              # Configuration
├── data/                        # Agent outputs (auto-generated)
│   ├── approved_user_goal.json
│   ├── approved_files.json
│   └── approved_schema.json
└── sample_data/                 # Your data files go here
    ├── employee_roster.csv
    ├── certifications.csv
    └── project_assignments.csv
```

## How It Works

### Step 1: Define Your Goal

```
Agent: What would you like this knowledge graph to help you do?
You:   Find experts quickly and validate their skills against real work.
Agent: ✓ Goal saved: "expertise location system"
```

### Step 2: Select Data

```
Agent: I found these files:
       - employee_roster.csv (5 records)
       - certifications.csv (7 records)
       - project_assignments.csv (8 records)
       
       Recommend using all. Approve?
You:   Yes
```

### Step 3: Design Schema

```
Agent: Proposed schema:
       
       Nodes: Person, Skill, Project, Certification
       
       Relationships:
       - CLAIMS_SKILL (Person → Skill)
       - WORKED_ON (Person → Project)
       - HAS_CERTIFICATION (Person → Certification)
       
You:   Approved
```

### Step 4: Build

```
Agent: Building graph...
       ✓ 5 Person nodes
       ✓ 12 Skill nodes
       ✓ 4 Project nodes
       ✓ 45 relationships
       
       Done!
```

## Multi-Source Validation

The real power: validating claims against evidence.

| Evidence | Confidence |
|----------|------------|
| Claimed on resume | +0.3 |
| Used in project | +0.4 |
| Has certification | +0.3 |
| **Validated** | **1.0** |

Query for validated experts:

```cypher
MATCH (p:Person)-[:CLAIMS_SKILL]->(s:Skill {name: "Python"})
WHERE EXISTS((p)-[:WORKED_ON]->(:Project)-[:REQUIRED]->(s))
   OR EXISTS((p)-[:HAS_CERTIFICATION]->()-[:CERTIFIES]->(s))
RETURN p.name
```

## Requirements

- Python 3.8+
- OpenAI API key (GPT-4 recommended)
- Neo4j database (local or cloud)

## Configuration

Copy `.env.example` to `.env` and fill in:

```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password
```

## Running Individual Agents

You can run agents separately:

```bash
# Just define goals
python -m agents.user_intent_agent

# Just select files
python -m agents.file_selection_agent

# Just design schema
python -m agents.schema_proposal_agent

# Just build graph
python -m agents.graph_builder
```

## License

MIT

## Contributing

PRs welcome. Please open an issue first to discuss.
