import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import random
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import networkx as nx
import pandas as pd
from topology import SpaceNetwork
from dtn_epidemic import DTNEpidemic
from dtn_prophet import DTNProphet

class SRERGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Simulación SRER - Redes Tolerantes a Retardos")
        self.root.geometry("1200x800")
        
        self.network = SpaceNetwork()
        self.simulator_running = False
        self.current_protocol = None
        self.simulation_results = []
        
        self.setup_gui()
    
    def setup_gui(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        left_frame = ttk.LabelFrame(main_frame, text="Configuración", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.setup_configuration_frame(left_frame)
        self.setup_visualization_frame(right_frame)
    
    def setup_configuration_frame(self, parent):
        # Protocolo DTN
        ttk.Label(parent, text="Protocolo:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.protocol_var = tk.StringVar(value="epidemic")
        protocol_frame = ttk.Frame(parent)
        protocol_frame.grid(row=0, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(protocol_frame, text="Epidemic", variable=self.protocol_var, 
                       value="epidemic").pack(anchor=tk.W)
        ttk.Radiobutton(protocol_frame, text="PROPHET", variable=self.protocol_var, 
                       value="prophet").pack(anchor=tk.W)
        
        ttk.Label(parent, text="Origen:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.source_var = tk.StringVar()
        self.source_combo = ttk.Combobox(parent, textvariable=self.source_var, state="readonly", width=12)
        
        available_nodes = self.network.get_available_nodes()
        self.source_combo['values'] = available_nodes
        self.source_combo.grid(row=1, column=1, sticky=tk.W+tk.E, pady=5)
        self.source_combo.set('Tierra')
        
        ttk.Label(parent, text="Destino:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky=tk.W, pady=5)
        self.dest_var = tk.StringVar()
        self.dest_combo = ttk.Combobox(parent, textvariable=self.dest_var, state="readonly", width=12)
        self.dest_combo['values'] = available_nodes
        self.dest_combo.grid(row=2, column=1, sticky=tk.W+tk.E, pady=5)
        self.dest_combo.set('Luna')
        
        ttk.Label(parent, text="Mensajes:", font=('Arial', 10, 'bold')).grid(row=3, column=0, sticky=tk.W, pady=5)
        self.bundles_var = tk.StringVar(value="5")
        bundles_spin = ttk.Spinbox(parent, from_=1, to=20, textvariable=self.bundles_var, width=10)
        bundles_spin.grid(row=3, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(parent, text="Escenario:", font=('Arial', 10, 'bold')).grid(row=4, column=0, sticky=tk.W, pady=5)
        self.scenario_var = tk.StringVar(value="stable")
        scenario_frame = ttk.Frame(parent)
        scenario_frame.grid(row=4, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(scenario_frame, text="Estable", variable=self.scenario_var, value="stable").pack(anchor=tk.W)
        ttk.Radiobutton(scenario_frame, text="Intermitente", variable=self.scenario_var, value="intermittent").pack(anchor=tk.W)
        
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        self.start_button = ttk.Button(button_frame, text="▶ Iniciar", command=self.start_simulation, width=12)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="⏹ Detener", command=self.stop_simulation, state=tk.DISABLED, width=10)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.export_button = ttk.Button(button_frame, text="💾 Exportar", command=self.export_results, width=12, state=tk.DISABLED)
        self.export_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(parent, text="Eventos:", font=('Arial', 10, 'bold')).grid(row=6, column=0, columnspan=2, sticky=tk.W, pady=(20,5))
        self.log_text = scrolledtext.ScrolledText(parent, width=45, height=22, font=('Consolas', 9))
        self.log_text.grid(row=7, column=0, columnspan=2, sticky=tk.W+tk.E+tk.N+tk.S)
        
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(7, weight=1)
    
    def setup_visualization_frame(self, parent):
        self.topology_fig = Figure(figsize=(10, 8))
        self.topology_canvas = FigureCanvasTkAgg(self.topology_fig, parent)
        self.topology_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.draw_initial_topology()
    
    def draw_initial_topology(self):
        self.topology_fig.clear()
        ax = self.topology_fig.add_subplot(111)
        
        pos = self.network.get_node_positions()
        node_colors = self.network.get_node_colors()
        
        # Separar edges por estilo
        solid_edges = []
        dashed_edges = []
        
        for u, v, data in self.network.graph.edges(data=True):
            if data.get('style') == 'dashed':
                dashed_edges.append((u, v))
            else:
                solid_edges.append((u, v))
        
        # Dibujar edges sólidos
        nx.draw_networkx_edges(self.network.graph, pos, edgelist=solid_edges,
                             ax=ax, width=2, edge_color='black', alpha=0.7, style='solid')
        
        # Dibujar edges punteados
        nx.draw_networkx_edges(self.network.graph, pos, edgelist=dashed_edges,
                             ax=ax, width=2, edge_color='black', alpha=0.5, style='dashed')
        
        # Dibujar nodos
        nx.draw_networkx_nodes(self.network.graph, pos, ax=ax, node_color=node_colors,
                              node_size=3300, alpha=0.9)
        
        # Dibujar etiquetas de nodos
        nx.draw_networkx_labels(self.network.graph, pos, ax=ax, font_weight='bold',
                               font_size=11, font_color='white')
        
        # Etiquetas de edges
        edge_labels = {}
        for u, v, d in self.network.graph.edges(data=True):
            edge_labels[(u, v)] = f"{d['delay']}s\n{d['availability']*100}%"
        
        nx.draw_networkx_edge_labels(self.network.graph, pos, edge_labels=edge_labels, 
                                   ax=ax, font_size=8)
        
        ax.set_title("Simulación SRER - Red Espacial", fontsize=16, fontweight='bold')
        ax.axis('off')
        self.topology_canvas.draw()
    
    def update_topology_visualization(self, highlight_nodes=None):
        # SOLO CAMBIOS DE COLOR EN NODOS
        self.topology_fig.clear()
        ax = self.topology_fig.add_subplot(111)
        
        pos = self.network.get_node_positions()
        node_colors = self.network.get_node_colors()
        
        # Cambio de color en nodos origen y destino
        if highlight_nodes:
            for i, node in enumerate(self.network.graph.nodes()):
                if node in highlight_nodes:
                    if node == highlight_nodes[0]:
                        node_colors[i] = 'lime'  # Origen en verde
                    else:
                        node_colors[i] = 'orange'  # Destino en naranja
        
        # Separar edges por estilo
        solid_edges = []
        dashed_edges = []
        
        for u, v, data in self.network.graph.edges(data=True):
            if data.get('style') == 'dashed':
                dashed_edges.append((u, v))
            else:
                solid_edges.append((u, v))
        
        # Dibujar edges sólidos
        nx.draw_networkx_edges(self.network.graph, pos, edgelist=solid_edges,
                             ax=ax, width=2, edge_color='black', alpha=0.7, style='solid')
        
        # Dibujar edges punteados
        nx.draw_networkx_edges(self.network.graph, pos, edgelist=dashed_edges,
                             ax=ax, width=2, edge_color='black', alpha=0.5, style='dashed')
        
        # Dibujar nodos
        nx.draw_networkx_nodes(self.network.graph, pos, ax=ax, node_color=node_colors,
                              node_size=3300, alpha=0.9)
        
        # Dibujar etiquetas de nodos
        nx.draw_networkx_labels(self.network.graph, pos, ax=ax, font_weight='bold',
                               font_size=11, font_color='white')
        
        # Etiquetas de edges
        edge_labels = {}
        for u, v, d in self.network.graph.edges(data=True):
            edge_labels[(u, v)] = f"{d['delay']}s\n{d['availability']*100}%"
        
        nx.draw_networkx_edge_labels(self.network.graph, pos, edge_labels=edge_labels, 
                                   ax=ax, font_size=8)
        
        protocol_name = "Epidemic" if hasattr(self.current_protocol, 'copy_limit') else "PROPHET"
        scenario_name = "Estable" if self.scenario_var.get() == "stable" else "Intermitente"
        
        ax.set_title(f"Simulación SRER - Protocolo {protocol_name} ({scenario_name})", 
                    fontsize=14, fontweight='bold')
        ax.axis('off')
        self.topology_canvas.draw()
    
    def log_message(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def start_simulation(self):
        if self.simulator_running:
            return
        
        source = self.source_var.get()
        destination = self.dest_var.get()
        
        if source == destination:
            messagebox.showerror("Error", "El nodo origen y destino deben ser diferentes")
            return
        
        self.simulator_running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.export_button.config(state=tk.DISABLED)
        self.log_text.delete(1.0, tk.END)
        self.simulation_results = []
        
        sim_thread = threading.Thread(target=self.run_simulation)
        sim_thread.daemon = True
        sim_thread.start()
    
    def stop_simulation(self):
        self.simulator_running = False
        self.log_message("⏹ Simulación detenida por el usuario")
    
    def run_simulation(self):
        try:
            source = self.source_var.get()
            destination = self.dest_var.get()
            num_bundles = int(self.bundles_var.get())
            scenario_type = self.scenario_var.get()
            protocol_type = self.protocol_var.get()
            
            if scenario_type == "stable":
                scenario = self.setup_stable_scenario()
            else:
                scenario = self.setup_intermittent_scenario()
            
            # Usar los protocolos DTN (MODIFICADO)
            if protocol_type == "epidemic":
                # Se pasa el escenario de fallo al constructor de Epidemic
                self.current_protocol = DTNEpidemic(self.network, copy_limit=5, failure_scenario=scenario_type)
                protocol_name = "Epidemic"
            else:
                # Se pasa el escenario de fallo al constructor de PROPHET
                self.current_protocol = DTNProphet(self.network, failure_scenario=scenario_type)
                protocol_name = "PROPHET"
            
            self.log_message(f"🚀 INICIANDO SIMULACIÓN")
            self.log_message(f"📡 Protocolo: {protocol_name}")
            self.log_message(f"🎯 Ruta: {source} → {destination}")
            self.log_message(f"📦 Mensajes: {num_bundles}")
            self.log_message(f"🌍 Escenario: {'Estable' if scenario_type == 'stable' else 'Intermitente'}")
            self.log_message("")
            
            # Crear bundles
            for i in range(num_bundles):
                if not self.simulator_running:
                    break
                self.current_protocol.create_bundle(source, destination, 1024)
                self.log_message(f"Mensaje {i+1}")
                time.sleep(0.3)
            
            current_time = 0
            time_step = 2
            simulation_time = 15
            
            while current_time < simulation_time and self.simulator_running:
                # Resaltar nodos origen y destino
                highlight_nodes = [source, destination]
                self.root.after(0, self.update_topology_visualization, highlight_nodes)
                
                # Mostrar actividad reciente
                recent_activity = self.current_protocol.get_recent_activity(10)
                for activity in recent_activity:
                    if activity['type'] == 'bundle_delivered':
                        self.log_message(f"✅ Entregado")
                    elif activity['type'] == 'transmission_failed':
                        self.log_message(f"❌ Falló")
                    elif activity['type'] == 'bundle_expired':
                        self.log_message(f"💀 Expirado")
                
                # Simular ventanas de contacto
                for (node1, node2), window in scenario['contact_windows'].items():
                    if random.random() < window['probability']:
                        self.current_protocol.simulate_contact_opportunity(node1, node2)
                
                # Limpiar bundles expirados
                self.current_protocol.cleanup_expired_bundles()
                
                current_time += time_step
                time.sleep(1.5)
                
                # Mostrar progreso periódico
                if current_time % 20 == 0:
                    metrics = self.current_protocol.get_metrics()
                    delivered = metrics['bundles_delivered']
                    total = metrics['bundles_created']
                    self.log_message(f"⏱️  Progreso: {delivered}/{total}")
                
                metrics = self.current_protocol.get_metrics()
                if metrics['bundles_delivered'] >= metrics['bundles_created']:
                    self.log_message("🎉 ¡Todos los mensajes entregados!")
                    break
            
            self.simulator_running = False
            
            self.collect_final_results(protocol_name, scenario_type)
            self.root.after(0, self.simulation_finished)
            
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
            self.root.after(0, self.simulation_error)
    
    def collect_final_results(self, protocol_name, scenario_type):
        self.simulation_results = []
        
        if not self.current_protocol:
            return
            
        total_bundles = len(self.current_protocol.bundles)
        delivered_bundles = sum(1 for b in self.current_protocol.bundles.values() if b.delivery_time)
        
        delivery_ratio = (delivered_bundles / total_bundles) * 100 if total_bundles > 0 else 0
        
        delivered_times = []
        for bundle in self.current_protocol.bundles.values():
            if bundle.delivery_time:
                delivery_time = bundle.delivery_time - bundle.creation_time
                delivered_times.append(delivery_time)
        
        mean_latency = sum(delivered_times) / len(delivered_times) if delivered_times else 0
        
        protocol_spanish = "Epidemic" if protocol_name == "Epidemic" else "PROPHET"
        scenario_spanish = "Estable" if scenario_type == "stable" else "Intermitente"
        
        for bundle_id, bundle in self.current_protocol.bundles.items():
            result = {
                'message_id': bundle_id,
                'src': bundle.source,
                'dst': bundle.destination,
                'delivered_time': bundle.delivery_time - bundle.creation_time if bundle.delivery_time else 0,
                'delivered_flag': 1 if bundle.delivery_time else 0,
                'num_hops': bundle.get_num_hops(),
                'delivery_ratio': delivery_ratio,
                'mean_latency': mean_latency,
                'protocolo': protocol_spanish,
                'escenario': scenario_spanish
            }
            self.simulation_results.append(result)
    
    def export_results(self):
        if not self.simulation_results:
            messagebox.showerror("Error", "No hay resultados para exportar")
            return
        
        try:
            df = pd.DataFrame(self.simulation_results)
            
            
            columns_order = ['message_id', 'src', 'dst', 'delivered_time', 'delivered_flag', 
                           'num_hops', 'delivery_ratio', 'mean_latency', 'protocolo', 'escenario']
            
            for col in columns_order:
                if col not in df.columns:
                    df[col] = None
            
            df = df[columns_order]
            filename = f"resultados_srer_{time.strftime('%Y%m%d_%H%M%S')}.csv"
            df.to_csv(filename, index=False)
            
            self.log_message(f"💾 Resultados exportados a: {filename}")
            messagebox.showinfo("Éxito", f"Resultados exportados a:\n{filename}")
            
        except Exception as e:
            self.log_message(f"❌ Error exportando: {str(e)}")
            messagebox.showerror("Error", f"No se pudieron exportar los resultados:\n{str(e)}")
    
    def simulation_finished(self):
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.export_button.config(state=tk.NORMAL)
            
            # Obtener todas las métricas, incluyendo transmission_failures
            final_metrics = self.current_protocol.get_metrics()
            total_failed_tx = final_metrics.get('transmission_failures', 0)
            
            total_bundles = len(self.current_protocol.bundles)
            delivered_bundles = sum(1 for b in self.current_protocol.bundles.values() if b.delivery_time)
            expired_bundles = sum(1 for b in self.current_protocol.bundles.values() if b.is_expired() and not b.delivery_time)
            
            delivery_ratio = (delivered_bundles / total_bundles) * 100 if total_bundles > 0 else 0
            failure_ratio = (expired_bundles / total_bundles) * 100 if total_bundles > 0 else 0
            
            self.log_message("")
            self.log_message("🏁 SIMULACIÓN COMPLETADA")
            self.log_message(f"✅ Mensajes entregados: {delivered_bundles}/{total_bundles} ({delivery_ratio:.1f}%)")
            
            # Métrica de Fallos de Entrega (el mensaje falló globalmente por expirar su TTL)
            self.log_message(f"❌ Fallos por Expiración (TTL): {expired_bundles}/{total_bundles} ({failure_ratio:.1f}%)")
            
            # NUEVA MÉTRICA: Fallos de Transmisión (el coste del overhead de Epidemic)
            self.log_message(f"💥 Fallos de TRANSMISIÓN: {total_failed_tx} intentos fallidos")
            
            if expired_bundles > 0:
                self.log_message("⚠️ ALGUNOS MENSAJES EXPIRARON (TTL)")
            elif total_failed_tx > 0:
                # Si se entregaron 100% pero hubo fallos de TX, es importante mencionarlo
                self.log_message("🎉 ¡TODOS los mensajes llegaron! (A pesar de los fallos de transmisión)")
            else:
                self.log_message("🎉 ¡TODOS los mensajes llegaron!")

            self.log_message("💾 Usa el botón 'Exportar CSV' para guardar los resultados")
    
    def simulation_error(self):
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.simulator_running = False
    
    def setup_stable_scenario(self):
        return {
            'name': 'Estable',
            'contact_windows': {
                ('Tierra', 'Satélite_1'): {'probability': 0.95, 'duration': 300},
                ('Tierra', 'Satélite_2'): {'probability': 0.90, 'duration': 280},
                ('Satélite_1', 'Luna'): {'probability': 0.90, 'duration': 240},
                ('Satélite_2', 'Luna'): {'probability': 0.85, 'duration': 220},
                ('Satélite_1', 'Marte'): {'probability': 0.80, 'duration': 180},
                ('Satélite_2', 'Marte'): {'probability': 0.75, 'duration': 160},
                ('Luna', 'Marte'): {'probability': 0.85, 'duration': 150},
                ('Tierra', 'Marte'): {'probability': 0.70, 'duration': 120},
                ('Tierra', 'Luna'): {'probability': 0.65, 'duration': 100}
            }
        }
    
    def setup_intermittent_scenario(self):
        return {
            'name': 'Intermitente',
            'contact_windows': {
                ('Tierra', 'Satélite_1'): {'probability': 0.50, 'duration': 30},
                ('Tierra', 'Satélite_2'): {'probability': 0.45, 'duration': 20},
                ('Satélite_1', 'Luna'): {'probability': 0.45, 'duration': 15},
                ('Satélite_2', 'Luna'): {'probability': 0.40, 'duration': 10},
                ('Satélite_1', 'Marte'): {'probability': 0.35, 'duration': 8},
                ('Satélite_2', 'Marte'): {'probability': 0.30, 'duration': 5},
                ('Luna', 'Marte'): {'probability': 0.35, 'duration': 3},
                ('Tierra', 'Marte'): {'probability': 0.25, 'duration': 1},
                ('Tierra', 'Luna'): {'probability': 0.20, 'duration': 1}
            }
            
        }

def main():
    root = tk.Tk()
    app = SRERGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()