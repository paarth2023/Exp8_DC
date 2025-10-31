# Objectives

> We have to implement the project and host it on Docker or AWS to show it as a distributed system working coherently between multiple nodes.

## 🧠 **Goal**

To design and deploy a **distributed collaborative notepad** (like Notepad.pw or Etherpad) that demonstrates **data replication** and **consistency models** across multiple peers in **P2P and hybrid** topologies — all through a **web-based interface** hosted on **AWS/Docker**.

---

## 🧩 **High-Level Architecture**

You’ll have:

- 🧍‍♂️ Multiple **clients (peers)** — connected via browser-based front-end
    
- ⚙️ A **replication and synchronization layer** (handles updates, consistency, etc.)
    
- 🌐 A **network layer** (handles peer discovery, messaging, hybrid topology logic)
    
- 💾 A **persistence layer** (local storage or cloud DB replication)
    
- 📡 A **web backend/API or signaling server** for hybrid mode (optional central node)
    
- ☁️ Deployment layer (AWS EC2 + Docker containers for each node/peer)
    

---

## 🏗️ **Stage-wise Workflow**

### **Stage 1: Foundation Setup**

**Objective:** Get the base app working — a simple notepad that syncs text.

**Tasks:**

1. **Frontend**
    
    - Create a simple web UI (HTML/CSS/JS or React/Vue)
        
    - Include a text editor area (like `<textarea>` or CodeMirror)
        
    - Button to "connect" to peers or "create a room"
        
2. **Backend**
    
    - Simple Node.js/Express server (acts as signaling + message relay)
        
    - REST endpoints or WebSocket channels for broadcasting updates
        
3. **Local Testing**
    
    - Multiple browser tabs = multiple peers
        
    - Broadcast text updates to all peers in the same room
        
    - Implement **basic eventual consistency** (last-write-wins or timestamp-based merge)
        

✅ **Deliverable:** Working demo of a collaborative notepad using WebSockets.

---

### **Stage 2: Add Distributed Layer (P2P + Hybrid Mode)**

**Objective:** Eliminate reliance on a central server for communication (except for initial peer discovery in hybrid mode).

**Tasks:**

1. **Implement Peer-to-Peer Networking**
    
    - Use **WebRTC DataChannels** for peer communication
        
    - Build or integrate a **signaling server** (WebSocket or Socket.io) for peer discovery
        
    - Once peers connect, they share messages directly (no central server for text sync)
        
2. **Topology Switching**
    
    - Add option to switch between:
        
        - 🧩 **P2P mode** (no central node, all peers talk directly)
            
        - 🏢 **Hybrid mode** (one node acts as coordinator/server)
            
    - You can visualize topology connections using a simple graph view (like a network diagram)
        

✅ **Deliverable:** A web app that can switch between P2P and hybrid modes, syncing text among peers.

---

### **Stage 3: Implement Data Consistency Models**

**Objective:** Demonstrate how consistency models affect updates.

**Consistency models to demonstrate:**

1. **Eventual Consistency** — Changes propagate slowly, conflicts resolved by last-write-wins.
    
2. **Strong Consistency** — A central coordinator confirms writes before updates propagate.
    
3. **Causal Consistency** — Use vector clocks or Lamport timestamps to order updates.
    

**Tasks:**

1. Add dropdown to select **consistency model** (e.g., in app UI)
    
2. Implement different replication behaviors for each:
    
    - Eventual → async propagation
        
    - Strong → require central ack
        
    - Causal → timestamp or version vector-based ordering
        
3. Visually indicate state lag or conflicts between peers (small color indicator or popup)
    

✅ **Deliverable:** Interactive demo showing how different consistency models behave under concurrent edits.

---

### **Stage 4: Replication Mechanisms**

**Objective:** Implement and visualize **replication** between peers/nodes.

**Tasks:**

1. **Implement replication policies:**
    
    - **Synchronous replication** (update all nodes at once)
        
    - **Asynchronous replication** (updates in background)
        
2. **Visualize replication**
    
    - Show “replica nodes” syncing
        
    - Add “simulate delay/failure” button to test behavior
        
3. **Conflict Handling**
    
    - Implement conflict resolution strategies (timestamp, version vector, CRDT)
        

✅ **Deliverable:** Graphical visualization of replication + consistency effects under delay/failure.

---

### **Stage 5: Deployment & Hosting**

**Objective:** Make it production-ready and deployable for demonstration.

**Tasks:**

1. **Dockerize the Application**
    
    - Create Dockerfile for frontend + backend
        
    - Each peer node = a container instance
        
2. **Deploy to AWS**
    
    - Use AWS EC2 (for signaling server)
        
    - Deploy multiple containers simulating distributed peers
        
3. **Host Frontend**
    
    - AWS S3/EC2 or Vercel/Netlify for public access
        
4. **Demonstration setup**
    
    - Launch 3+ peers
        
    - Show how replication and consistency work across them live
        

✅ **Deliverable:** Fully hosted web-based distributed notepad demo.

---

## 🧭 **Team Role Distribution**

|Role|Responsibility|
|---|---|
|🖥️ Frontend Dev|Build the UI, integrate WebRTC & WebSocket client logic|
|⚙️ Backend Dev|Handle signaling server, message routing, replication API|
|🔗 Distributed Systems Lead|Implement consistency models, CRDTs, vector clocks|
|☁️ DevOps Lead|Handle Docker, AWS setup, deployment scripts|
|📊 Visualization & Docs|Build topology and replication visualizations, prepare experiment report|

## Docker vs AWS

Let’s compare **Docker** and **AWS** in your exact context — a **distributed notepad app demonstrating replication and consistency models** — and then I’ll give a recommendation depending on your **goal (demo vs evaluation vs scalability)**.

---

## ⚖️ **1. What Each One Actually Does**

| Platform   | What it Actually Provides                                                                                                                                                                                           |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Docker** | A **containerization** tool — packages your app (frontend + backend + dependencies) into isolated environments. Great for **local simulation** and **reproducibility**.                                             |
| **AWS**    | A **cloud hosting provider** — gives you real servers (EC2), container orchestration (ECS/EKS), databases (S3/DynamoDB/RDS), and networking. Ideal for **public hosting**, **scalability**, and **demonstrations**. |

---
## ⚙️ **2. What Each Helps You Demonstrate in Your Experiment**

| Aspect                                    | Docker                                                            | AWS                                                                                     |
| ----------------------------------------- | ----------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| **Distributed replication simulation**    | ✅ Easily run multiple containerized peers locally (or across VMs) | ✅ Deploy multiple nodes across regions for _real_ network latency and replication delay |
| **Peer-to-peer networking (WebRTC)**      | ✅ Works locally for testing                                       | ✅ Works over internet with real NAT/firewall traversal                                  |
| **Consistency models demo**               | ✅ Perfect for classroom/lab demos                                 | ✅ More realistic for live external access                                               |
| **Ease of setup**                         | 🟩 Super quick (just run `docker-compose up`)                     | 🟥 Harder (EC2 setup, network rules, domain, SSL)                                       |
| **Hosting a public web demo**             | 🟥 Not ideal unless you also host Docker on cloud                 | 🟩 Ideal for public link demonstration                                                  |
| **Cost**                                  | 🟩 Free/local                                                     | 🟧 Free-tier possible but limited (needs careful config)                                |
| **Instructor evaluation (lab practical)** | ✅ Enough if demonstrated with multiple local nodes                | ✅ If they want _cloud deployment_, it looks more professional                           |

---

## 🧭 **Final Recommendation Summary**

| Scenario                          | Best Choice        | Reason                                                                  |
| --------------------------------- | ------------------ | ----------------------------------------------------------------------- |
| Local testing & replication logic | **Docker**         | Simulate multiple peers quickly                                         |
| Hosting web demo for instructor   | **AWS (EC2 + S3)** | Publicly accessible and realistic                                       |
| Demonstrating hybrid topology     | **Both**           | Use AWS EC2 as the hybrid coordinator + Docker containers as peer nodes |

---

## Time Distribution

| Stage                                    | Tasks                                                                              | Estimated Time | Notes                                                                                                               |
| ---------------------------------------- | ---------------------------------------------------------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------- |
| **1️⃣ Foundation Setup**                 | Basic web UI, simple collaborative notepad using WebSockets, local testing         | 1–2 weeks      | Setup frontend & backend, broadcast messages, test local tabs. Should be fast if using React + Socket.io.           |
| **2️⃣ Distributed Layer (P2P + Hybrid)** | WebRTC integration, peer discovery, hybrid topology toggle                         | 2–3 weeks      | P2P can be tricky (NAT traversal, multiple peers). Hybrid is easier with one central coordinator.                   |
| **3️⃣ Consistency Models**               | Eventual, strong, causal consistency; conflict resolution                          | 2–3 weeks      | CRDTs or Lamport/vector clocks need careful design. Start with simple last-write-wins to demo eventual consistency. |
| **4️⃣ Replication & Visualization**      | Async/sync replication, network delay simulation, conflict visualizations          | 1–2 weeks      | Graphical visualization of nodes + text sync will impress. D3.js or Cytoscape.js works well.                        |
| **5️⃣ Deployment & Hosting**             | Dockerize app, deploy signaling server + frontend to AWS, test multiple nodes live | 1–2 weeks      | AWS setup + SSL + multiple container coordination can be tedious but manageable.                                    |