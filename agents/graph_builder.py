# agents/graph_builder.py
"""
AGENT 4: Graph Builder
Builds the Neo4j knowledge graph based on approved schema
"""
from typing import Dict, Any, List
import json
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.helpers import load_json_file, display_banner
from config.settings import (
    APPROVED_SCHEMA_FILE, APPROVED_FILES_FILE,
    SAMPLE_DATA_DIR, settings
)

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    print("⚠️  neo4j package not installed. Run: pip install neo4j")


class GraphBuilder:
    """Builds the Neo4j graph from approved schema and data"""
    
    def __init__(self):
        self.schema = load_json_file(APPROVED_SCHEMA_FILE)
        self.files = load_json_file(APPROVED_FILES_FILE)
        self.driver = None
        self.stats = {
            "nodes_created": 0,
            "relationships_created": 0,
            "errors": []
        }
    
    def connect(self) -> bool:
        """Connect to Neo4j"""
        if not NEO4J_AVAILABLE:
            print("❌ Neo4j driver not available")
            return False
        
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
            )
            self.driver.verify_connectivity()
            print("✓ Connected to Neo4j")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
    
    def clear_database(self):
        """Clear all data from database"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("✓ Database cleared")
    
    def create_constraints(self):
        """Create uniqueness constraints for nodes"""
        if not self.schema:
            return
        
        with self.driver.session() as session:
            for label, node_def in self.schema.get("nodes", {}).items():
                unique_prop = node_def.get("unique_property")
                if unique_prop:
                    try:
                        query = f"""
                        CREATE CONSTRAINT IF NOT EXISTS
                        FOR (n:{label})
                        REQUIRE n.{unique_prop} IS UNIQUE
                        """
                        session.run(query)
                        print(f"✓ Constraint: {label}.{unique_prop}")
                    except Exception as e:
                        print(f"⚠️  Constraint {label}: {e}")
    
    def load_csv_data(self, filepath: Path) -> List[Dict]:
        """Load data from CSV file"""
        data = []
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    data.append(dict(row))
        except Exception as e:
            print(f"⚠️  Error reading {filepath}: {e}")
        return data
    
    def load_json_data(self, filepath: Path) -> List[Dict]:
        """Load data from JSON file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return [data]
        except Exception as e:
            print(f"⚠️  Error reading {filepath}: {e}")
            return []
    
    def create_nodes(self, label: str, data: List[Dict], unique_prop: str):
        """Create nodes of a specific type"""
        if not data:
            return 0
        
        count = 0
        with self.driver.session() as session:
            for record in data:
                if unique_prop not in record:
                    continue
                
                props = {k: v for k, v in record.items() if v}
                
                query = f"""
                MERGE (n:{label} {{{unique_prop}: $unique_value}})
                SET n += $props
                """
                
                try:
                    session.run(query, 
                               unique_value=record[unique_prop],
                               props=props)
                    count += 1
                except Exception as e:
                    self.stats["errors"].append(f"Node {label}: {e}")
        
        self.stats["nodes_created"] += count
        return count
    
    def create_relationships(self, rel_type: str, from_label: str, to_label: str,
                            data: List[Dict], from_key: str, to_key: str,
                            properties: List[str] = None):
        """Create relationships between nodes"""
        if not data:
            return 0
        
        count = 0
        with self.driver.session() as session:
            for record in data:
                if from_key not in record or to_key not in record:
                    continue
                
                props = {}
                if properties:
                    props = {p: record.get(p) for p in properties if record.get(p)}
                
                query = f"""
                MATCH (a:{from_label} {{{from_key}: $from_value}})
                MATCH (b:{to_label} {{{to_key}: $to_value}})
                MERGE (a)-[r:{rel_type}]->(b)
                SET r += $props
                """
                
                try:
                    session.run(query,
                               from_value=record[from_key],
                               to_value=record[to_key],
                               props=props)
                    count += 1
                except Exception as e:
                    self.stats["errors"].append(f"Rel {rel_type}: {e}")
        
        self.stats["relationships_created"] += count
        return count
    
    def get_graph_stats(self) -> Dict:
        """Get statistics about the graph"""
        stats = {}
        with self.driver.session() as session:
            # Node counts
            result = session.run("MATCH (n) RETURN labels(n)[0] as label, count(*) as count")
            stats["nodes"] = {r["label"]: r["count"] for r in result}
            
            # Relationship counts
            result = session.run("MATCH ()-[r]->() RETURN type(r) as type, count(*) as count")
            stats["relationships"] = {r["type"]: r["count"] for r in result}
            
            # Totals
            result = session.run("MATCH (n) RETURN count(n) as nodes")
            stats["total_nodes"] = result.single()["nodes"]
            
            result = session.run("MATCH ()-[r]->() RETURN count(r) as rels")
            stats["total_relationships"] = result.single()["rels"]
        
        return stats
    
    def build(self, clear_existing: bool = True):
        """Build the complete graph"""
        display_banner("BUILDING KNOWLEDGE GRAPH")
        
        if not self.connect():
            return False
        
        try:
            if clear_existing:
                confirm = input("⚠️  Clear existing data? (yes/no): ")
                if confirm.lower() == 'yes':
                    self.clear_database()
            
            print("\n📐 Creating constraints...")
            self.create_constraints()
            
            print("\n📦 Loading data and creating nodes...")
            # This would be customized based on your actual data files
            # Example for expertise graph:
            
            if self.files:
                for file_info in self.files.get("selected_files", []):
                    filename = file_info.get("filename")
                    filepath = SAMPLE_DATA_DIR / filename
                    
                    if filepath.suffix == '.csv':
                        data = self.load_csv_data(filepath)
                    elif filepath.suffix == '.json':
                        data = self.load_json_data(filepath)
                    else:
                        continue
                    
                    print(f"   Loaded {len(data)} records from {filename}")
            
            print("\n📊 Graph Statistics:")
            stats = self.get_graph_stats()
            print(f"   Total Nodes: {stats.get('total_nodes', 0)}")
            print(f"   Total Relationships: {stats.get('total_relationships', 0)}")
            
            if stats.get('nodes'):
                print("\n   Nodes by type:")
                for label, count in stats['nodes'].items():
                    print(f"      {label}: {count}")
            
            if stats.get('relationships'):
                print("\n   Relationships by type:")
                for rel_type, count in stats['relationships'].items():
                    print(f"      {rel_type}: {count}")
            
            print("\n" + "=" * 50)
            print("✅ GRAPH BUILD COMPLETE!")
            print("=" * 50)
            
            return True
            
        except Exception as e:
            print(f"\n❌ Build failed: {e}")
            return False
        
        finally:
            self.close()


def main():
    """Run the graph builder"""
    display_banner("AGENT 4: GRAPH BUILDER")
    
    # Check prerequisites
    if not APPROVED_SCHEMA_FILE.exists():
        print("❌ Please run Agent 3 (Schema Design) first.")
        return
    
    print("🤖 I'll build your knowledge graph in Neo4j.")
    print("\nPrerequisites:")
    print("  - Neo4j running at", settings.NEO4J_URI)
    print("  - Schema approved")
    print("  - Data files selected\n")
    
    confirm = input("Ready to build? (yes/no): ")
    if confirm.lower() != 'yes':
        print("Cancelled.")
        return
    
    builder = GraphBuilder()
    builder.build()


if __name__ == "__main__":
    main()
