from neo4j import GraphDatabase

class ShipKnowledgeGraph:
    def __init__(self):
        self.driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))
    
    def detect_fake_plate(self, mmsi):
        with self.driver.session() as session:
            result = session.run("MATCH (s:Ship {mmsi: $mmsi}) RETURN s.violation", mmsi=mmsi)
            return result.single()["s.violation"] if result.single() else "正常"