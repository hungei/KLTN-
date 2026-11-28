import os
import sys
from typing import Any, Dict, List, Optional
from neo4j import GraphDatabase, Driver
from dotenv import load_dotenv

# Ensure stdout supports utf-8 if possible
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

load_dotenv()

class Neo4jConnection:
    """
    Singleton managing Neo4j connection and query execution.
    """
    _instance: Optional["Neo4jConnection"] = None
    _driver: Optional[Driver] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Neo4jConnection, cls).__new__(cls)
            cls._instance._init_driver()
        return cls._instance

    def _init_driver(self):
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        username = os.getenv("NEO4J_USERNAME", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "hung2004@")

        try:
            self._driver = GraphDatabase.driver(uri, auth=(username, password))
            self._driver.verify_connectivity()
            print(f"[Neo4jConnection] Connected successfully to Neo4j at {uri}")
        except Exception as e:
            print(f"[Neo4jConnection] Error connecting to Neo4j: {e}")
            raise e

    def execute_query(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Execute Cypher query and return list of records as dicts.
        """
        if not self._driver:
            self._init_driver()

        try:
            with self._driver.session() as session:
                result = session.run(query, parameters or {})
                return [record.data() for record in result]
        except Exception as e:
            print(f"[Neo4jConnection] Error executing query: {e}")
            raise e

    def health_check(self) -> bool:
        """
        Check Neo4j connectivity status.
        """
        try:
            if not self._driver:
                return False
            self._driver.verify_connectivity()
            return True
        except Exception:
            return False

    def close(self):
        """
        Close Neo4j driver connection.
        """
        if self._driver:
            self._driver.close()
            self._driver = None
            print("[Neo4jConnection] Closed Neo4j driver connection.")


# Default instance
neo4j_db = Neo4jConnection()
