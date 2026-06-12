
import networkx as nx
import matplotlib.pyplot as plt
from node_types import NodeType

class SpaceNetwork:
    def __init__(self):
        self.graph = nx.Graph()
        self.setup_topology()
    
    def setup_topology(self):
        # Nodos con nombres en español
        nodes = {
            'Tierra': {
                'type': NodeType.EARTH, 
                'subnet': '10.0.0.0/24', 
                'services': ['DNS', 'NTP', 'DTN Custody', 'Storage'],
                'position': (0, 0)
            },
            'Satélite_1': {
                'type': NodeType.SATELLITE, 
                'subnet': '10.0.1.0/24', 
                'services': ['Forwarder', 'Buffer'],
                'position': (1, 1)
            },
            'Satélite_2': {
                'type': NodeType.SATELLITE, 
                'subnet': '10.0.1.0/24', 
                'services': ['Forwarder', 'Buffer'],
                'position': (1, -0.5)
            },
            'Luna': {
                'type': NodeType.MOON, 
                'subnet': '10.0.2.0/24', 
                'services': ['DTN Custody', 'Storage'],
                'position': (2, 0.5)
            },
            'Marte': {
                'type': NodeType.MARS, 
                'subnet': '10.0.3.0/24', 
                'services': ['DTN Custody', 'Storage'],
                'position': (3, 0)
            }
        }
        
        for node_id, attributes in nodes.items():
            self.graph.add_node(node_id, **attributes)
        
        
        links = [
            # Satélite 1 - LÍNEAS Nomales)
            ('Tierra', 'Satélite_1', {'delay': 0.1, 'bandwidth': '100Mbps', 'availability': 0.95, 'style': 'solid'}),
            ('Satélite_1', 'Luna', {'delay': 0.2, 'bandwidth': '50Mbps', 'availability': 0.85, 'style': 'solid'}),
            ('Satélite_1', 'Marte', {'delay': 0.8, 'bandwidth': '20Mbps', 'availability': 0.70, 'style': 'solid'}),
            
            # Satélite 2 - LÍNEAS Nomales)
            ('Tierra', 'Satélite_2', {'delay': 0.15, 'bandwidth': '80Mbps', 'availability': 0.80, 'style': 'solid'}),
            ('Satélite_2', 'Luna', {'delay': 0.25, 'bandwidth': '40Mbps', 'availability': 0.75, 'style': 'solid'}),
            ('Satélite_2', 'Marte', {'delay': 0.9, 'bandwidth': '15Mbps', 'availability': 0.60, 'style': 'solid'}),
            
            # Conexiones directas
            ('Luna', 'Marte', {'delay': 0.5, 'bandwidth': '10Mbps', 'availability': 0.75, 'style': 'solid'}),
            
            # TIERRA-MARTE - LÍNEA PUNTEADA (menos confiable)
            ('Tierra', 'Marte', {'delay': 1.0, 'bandwidth': '5Mbps', 'availability': 0.65, 'style': 'dashed'})
        ]
        
        for link in links:
            self.graph.add_edge(link[0], link[1], **link[2])
    
    def get_node_positions(self):
        return {
            'Tierra': (0, 0),
            'Satélite_1': (1, 1),
            'Satélite_2': (1, -0.5),
            'Luna': (2, 0.5),
            'Marte': (3, 0)
        }
    
    def get_node_colors(self):
        node_colors_map = {
            NodeType.EARTH: 'blue',
            NodeType.SATELLITE: 'green', 
            NodeType.MOON: 'gray',
            NodeType.MARS: 'red'
        }
        return [node_colors_map[self.graph.nodes[node]['type']] for node in self.graph.nodes()]
    
    def get_available_nodes(self):
        return list(self.graph.nodes())
    
    def visualize_topology(self, highlight_nodes=None, current_paths=None, active_transmissions=None):
        plt.figure(figsize=(12, 8))
        
        pos = self.get_node_positions()
        node_colors = self.get_node_colors()
        
        if highlight_nodes:
            for i, node in enumerate(self.graph.nodes()):
                if node in highlight_nodes:
                    if node == highlight_nodes[0]:
                        node_colors[i] = 'lime'
                    else:
                        node_colors[i] = 'orange'
        
        # DIBUJAR LA RED BASE CON ESTILOS DIFERENTES
        solid_edges = []
        dashed_edges = []
        
        for u, v, data in self.graph.edges(data=True):
            if data.get('style') == 'dashed':
                dashed_edges.append((u, v))
            else:
                solid_edges.append((u, v))
        
        # Dibujar enlaces sólidos (normales)
        nx.draw_networkx_edges(self.graph, pos, edgelist=solid_edges,
                             ax=plt.gca(), width=2, edge_color='black', 
                             alpha=0.7, style='solid')
        
        # Dibujar enlaces punteados (Tierra-Marte)
        nx.draw_networkx_edges(self.graph, pos, edgelist=dashed_edges,
                             ax=plt.gca(), width=2, edge_color='black', 
                             alpha=0.5, style='dashed')
        
        # Dibujar nodos
        nx.draw(self.graph, pos, node_color=node_colors, 
                node_size=2000, with_labels=True, font_weight='bold', 
                font_size=12, font_color='white', alpha=0.9)
        
        # ANIMACIÓN: Mensajes en tránsito (resaltar en rojo)
        active_edges = []
        if active_transmissions:
            for from_node, to_node, bundle_id in active_transmissions:
                if self.graph.has_edge(from_node, to_node):
                    active_edges.append((from_node, to_node))
        
        if active_edges:
            nx.draw_networkx_edges(self.graph, pos, edgelist=active_edges,
                                 ax=plt.gca(), width=6, edge_color='red', 
                                 alpha=0.8, style='solid')
        
        # Rutas completadas (resaltar en azul)
        if current_paths:
            for bundle_id, path in current_paths.items():
                if len(path) > 1:
                    path_edges = list(zip(path[:-1], path[1:]))
                    nx.draw_networkx_edges(self.graph, pos, edgelist=path_edges, 
                                         ax=plt.gca(), width=4, edge_color='blue', 
                                         alpha=0.7, style='dashed')
        
        # Etiquetas de enlaces
        edge_labels = {}
        for u, v, d in self.graph.edges(data=True):
            edge_labels[(u, v)] = f"{d['delay']}s\n{d['availability']*100}%"
        
        nx.draw_networkx_edge_labels(self.graph, pos, edge_labels=edge_labels, 
                                   ax=plt.gca(), font_size=7, 
                                   bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))
        
        # Leyenda explicativa
        plt.plot([], [], 'k-', linewidth=2, label='Enlace normal')
        plt.plot([], [], 'k--', linewidth=2, label='Enlace intermitente (Tierra-Marte)')
        plt.plot([], [], 'r-', linewidth=4, label='Mensaje en tránsito')
        plt.plot([], [], 'b--', linewidth=3, label='Ruta completada')
        plt.legend(loc='upper left', bbox_to_anchor=(0, 1), fontsize=10)
        
        plt.title("Simulación SRER - Red Espacial con 2 Satélites", fontsize=16, fontweight='bold')
        plt.axis('off')
        plt.tight_layout()
        plt.draw()
        plt.pause(0.1)

