#!/usr/bin/env python3
"""
Agentic Knowledge Graph Construction Pipeline
Orchestrates 4 agents to build a knowledge graph from data
"""
import sys
import json
from pathlib import Path

from agents.user_intent_agent import UserIntentAgent
from agents.file_selection_agent import FileSelectionAgent
from agents.schema_proposal_agent import SchemaProposalAgent
from agents.graph_builder import GraphBuilder
from config.settings import (
    APPROVED_USER_GOAL_FILE, APPROVED_FILES_FILE,
    APPROVED_SCHEMA_FILE, settings
)
from tools.helpers import display_banner


def run_agent_1():
    """Step 1: User Intent"""
    display_banner("STEP 1: USER INTENT AGENT")
    
    if APPROVED_USER_GOAL_FILE.exists():
        print("✅ Goal already approved")
        with open(APPROVED_USER_GOAL_FILE) as f:
            goal = json.load(f)
        print(f"   Type: {goal.get('kind_of_graph')}")
        return True
    
    print("🤖 Let's define your knowledge graph goals.\n")
    
    agent = UserIntentAgent()
    response = agent.chat("Hello, I want to build a knowledge graph.")
    print(f"\n🤖 Agent: {response}\n")
    
    while not agent.is_goal_approved():
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['quit', 'exit']:
                return False
            if not user_input:
                continue
            
            response = agent.chat(user_input)
            print(f"\n🤖 Agent: {response}\n")
        except KeyboardInterrupt:
            return False
    
    print("\n✅ Goal approved!")
    return True


def run_agent_2():
    """Step 2: File Selection"""
    display_banner("STEP 2: FILE SELECTION AGENT")
    
    if APPROVED_FILES_FILE.exists():
        print("✅ Files already selected")
        return True
    
    if not APPROVED_USER_GOAL_FILE.exists():
        print("❌ Please complete Step 1 first")
        return False
    
    print("🤖 Let's select your data files.\n")
    
    agent = FileSelectionAgent()
    response = agent.chat("Please scan the data directory and recommend files.")
    print(f"\n🤖 Agent: {response}\n")
    
    while not agent.is_selection_approved():
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['quit', 'exit']:
                return False
            if not user_input:
                continue
            
            response = agent.chat(user_input)
            print(f"\n🤖 Agent: {response}\n")
        except KeyboardInterrupt:
            return False
    
    print("\n✅ Files selected!")
    return True


def run_agent_3():
    """Step 3: Schema Design"""
    display_banner("STEP 3: SCHEMA DESIGN AGENT")
    
    if APPROVED_SCHEMA_FILE.exists():
        print("✅ Schema already approved")
        return True
    
    if not APPROVED_FILES_FILE.exists():
        print("❌ Please complete Step 2 first")
        return False
    
    print("🤖 Let's design your graph schema.\n")
    
    agent = SchemaProposalAgent()
    response = agent.chat("Please design a schema based on my goal and files.")
    print(f"\n🤖 Agent: {response}\n")
    
    while not agent.is_schema_approved():
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['quit', 'exit']:
                return False
            if not user_input:
                continue
            
            response = agent.chat(user_input)
            print(f"\n🤖 Agent: {response}\n")
        except KeyboardInterrupt:
            return False
    
    print("\n✅ Schema approved!")
    return True


def run_agent_4():
    """Step 4: Build Graph"""
    display_banner("STEP 4: GRAPH BUILDER")
    
    if not APPROVED_SCHEMA_FILE.exists():
        print("❌ Please complete Step 3 first")
        return False
    
    print("🤖 Ready to build your knowledge graph.\n")
    
    builder = GraphBuilder()
    return builder.build()


def main():
    """Run the complete pipeline"""
    display_banner("AGENTIC KNOWLEDGE GRAPH PIPELINE")
    
    print("This pipeline will guide you through 4 steps:")
    print("  1. Define your goals (User Intent Agent)")
    print("  2. Select data files (File Selection Agent)")
    print("  3. Design schema (Schema Design Agent)")
    print("  4. Build graph (Graph Builder)")
    print()
    
    # Validate config
    settings.validate()
    print()
    
    input("Press Enter to start...")
    
    # Run pipeline
    if not run_agent_1():
        print("\n⚠️  Pipeline stopped at Step 1")
        return
    
    if not run_agent_2():
        print("\n⚠️  Pipeline stopped at Step 2")
        return
    
    if not run_agent_3():
        print("\n⚠️  Pipeline stopped at Step 3")
        return
    
    if not run_agent_4():
        print("\n⚠️  Pipeline stopped at Step 4")
        return
    
    display_banner("🎉 PIPELINE COMPLETE!")
    
    print("Your knowledge graph is ready!")
    print()
    print("Outputs:")
    print(f"  - Goal:   {APPROVED_USER_GOAL_FILE}")
    print(f"  - Files:  {APPROVED_FILES_FILE}")
    print(f"  - Schema: {APPROVED_SCHEMA_FILE}")
    print()
    print("Next: Open Neo4j Browser to explore your graph")


if __name__ == "__main__":
    main()
