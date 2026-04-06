from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import osmnx as ox
import networkx as nx
import requests
from hospitals import hospitals

app = FastAPI()

# ✅ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

G = None

# 🔑 PUT YOUR API KEY HERE
API_KEY = "i6LWNMpfmtEyFMYGXKiOWzqipDN2FyPi"

# ✅ Load map once
def load_graph():
    global G
    if G is None:
        print("Loading map...")
        G = ox.graph_from_place("Nagpur, India", network_type="drive")
        print("Map loaded!")

# 🚦 REAL TRAFFIC FUNCTION
def get_travel_time(src, dest):
    try:
        url = f"https://api.tomtom.com/routing/1/calculateRoute/{src[0]},{src[1]}:{dest[0]},{dest[1]}/json?key={API_KEY}&traffic=true"

        response = requests.get(url)
        data = response.json()

        return data["routes"][0]["summary"]["travelTimeInSeconds"]

    except Exception as e:
        print("Traffic API error:", e)
        return float("inf")


@app.get("/")
def home():
    return {"message": "Smart Ambulance API Running with Real Traffic 🚦"}


@app.get("/smart-route")
def smart_route(lat: float, lon: float):
    try:
        load_graph()

        source = (lat, lon)

        best_hospital = None
        best_score = float("inf")
        best_route = None
        best_time = 0

        for hospital in hospitals:
            dest = (hospital["lat"], hospital["lon"])

            # 🚦 REAL traffic time
            travel_time = get_travel_time(source, dest)

            # 🧠 Smart scoring
            score = travel_time - (hospital["beds"] * 50)

            # 🗺️ Route (for visualization)
            orig_node = ox.distance.nearest_nodes(G, source[1], source[0])
            dest_node = ox.distance.nearest_nodes(G, dest[1], dest[0])
            route_nodes = nx.shortest_path(G, orig_node, dest_node, weight="length")

            if score < best_score:
                best_score = score
                best_hospital = hospital
                best_route = route_nodes
                best_time = travel_time

        # Convert route
        route_coords = [
            [G.nodes[node]["y"], G.nodes[node]["x"]] for node in best_route
        ]

        return {
            "route": route_coords,
            "hospital": best_hospital,
            "eta_minutes": round(best_time / 60, 2),
            "reason": "Optimized using REAL traffic + beds availability"
        }

    except Exception as e:
        return {"error": str(e)}