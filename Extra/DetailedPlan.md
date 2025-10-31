### **System Overview**

This system is essentially a decentralized note-making application with peer-to-peer (P2P) architecture. It has a combination of **system admin**, **strong peers**, and **user peers**, each playing a specific role to ensure data consistency, access control, and fault tolerance.

---

### **Key Components of the System:**

1. **System Admin Host (Peer)**: The central node responsible for the system's administration, deployment, and management. It will authenticate users and manage the overall system.
    
2. **Strong Peers**: A subset of peers responsible for maintaining the consistency and replication of notes across the network. They will synchronize note data and enforce transactions.
    
3. **User Peers**: Regular peers (users) who can create and modify notes with appropriate access permissions.
    
4. **Subnet-Only Architecture**: All peers and users must be on a single subnet, ensuring low-latency communication between them.
    

### **Technology Stack:**

- **Frontend**: ReactJS for building the interactive user interface.
    
- **Backend**: Node.js (Express.js) for managing the API and communication between peers.
    
- **Database**: In-memory (or distributed) database such as **Redis** or **LevelDB** for note storage and peer data.
    
- **Docker**: To containerize and deploy each component (system admin, strong peers, user nodes) independently in isolated environments.
    
- **Peer-to-Peer Networking**: WebSockets or **WebRTC** for real-time communication between peers.
    
- **Authentication**: JWT tokens and session-based authentication.
    
- **Consistency Protocol**: Paxos or Raft consensus algorithm to ensure strong consistency and fault tolerance.
    

---

### **Detailed Plan**

---

### 1. **System Admin Host (Peer)**:

- **Role**: The System Admin peer will function as the master node for managing system deployment, user login, and user access permissions. It will also oversee all interactions with the rest of the peers.
    
- **Tech Details**:
    
    - Deployed as a Docker container.
        
    - When the system admin logs in, they are authenticated using JWT tokens, which will be used to maintain the session for subsequent interactions.
        
    - The admin peer will have the ability to promote and demote other peers to strong peers and manage who has access to edit certain notes.
        
    - A **RESTful API** built using Node.js will handle authentication, note creation, editing, and access management requests.
        

---

### 2. **Strong Peers**:

- **Role**: These peers are responsible for managing the replication and consistency of notes across the entire network. Strong peers hold live peer information and transaction records.
    
- **Tech Details**:
    
    - **P2P Communication**: Strong peers will communicate with each other to maintain a **distributed database**.
        
    - **Consensus Protocol**: A distributed consensus algorithm (e.g., **Raft** or **Paxos**) will be implemented to ensure consistency between the strong peers. This will help in case of network failures or disagreements between peers regarding the state of the system.
        
    - **Replication**: Strong peers will replicate changes to notes (like new note creation, modifications, etc.) to other strong peers to ensure that there is no data loss.
        
    - **WebSockets or WebRTC**: Used for communication between peers, ensuring real-time synchronization.
        
    - **Note Versioning**: Each note will have a version identifier to track changes. If a user wants to edit an existing note, they need to check the latest version to avoid conflicts. Strong peers will handle this version synchronization.
        
    - **Admin Role in Peer Promotion**: The system admin can promote a user peer to a strong peer to handle specific tasks.
        
    - **Failure Handling**: Strong peers will maintain a list of all active peers and their states. If a strong peer fails or goes down, the other peers will elect a new strong peer to take over the responsibilities.
        

---

### 3. **User Peers**:

- **Role**: These are regular users who log into the system, create and edit notes, and request access to modify a note owned by someone else.
    
- **Tech Details**:
    
    - **Authentication**: Users authenticate using JWT tokens. Once authenticated, they can create new notes, edit existing notes (if permitted), or request access to edit others' notes.
        
    - **Web Interface (React)**: The front end will be a single-page application (SPA) built with **ReactJS**. It will allow users to interact with the system by creating, viewing, and editing notes.
        
    - **API Requests**: React will communicate with the backend (Node.js/Express API) to send note creation or update requests. These requests will be forwarded to the corresponding strong peer for validation and propagation.
        
    - **Access Requests**: If a user wants to edit a note that is not theirs, they must request access to modify the note. A request will be sent to the note's owner (via P2P communication), and the owner must approve or deny the request.
        

---

### 4. **Peer-to-Peer Network**:

- **Architecture**:
    
    - Every peer (system admin, strong, and user) communicates via a P2P network.
        
    - Each peer will have a unique identifier and will be able to query and interact with other peers.
        
    - **WebRTC** or **WebSockets** will be used to handle communication between peers in the subnet. This will allow for real-time synchronization of notes.
        

---

### 5. **Database**:

- **Storage**: A distributed database or in-memory database (like **Redis** or **LevelDB**) will store notes and their metadata across the P2P network.
    
    - **Note Information**: Each note will be stored as a JSON object with attributes such as:
        
        - Note ID
            
        - Author
            
        - Content (text)
            
        - Version
            
        - Edit History
            
        - Permissions (who can edit, who can view)
            
- **Synchronization**: Strong peers will synchronize the data between each other to ensure consistency. A **Raft** or **Paxos** protocol can be used to achieve consensus in case of conflicts or failures.
    

---

### 6. **Security and Permissions**:

- **Access Control**: Notes will have access control settings:
    
    - Owner: The user who created the note.
        
    - Editors: A list of users who have been granted permission to edit the note.
        
    - Viewers: A list of users who can view the note but not edit it.
        
- **Requests to Edit**: If a user wants to edit a note that they don’t own, they will have to send a request to the owner. The owner can approve or deny this request via the UI.
    

---

### 7. **Subnet Architecture**:

- **Subnet Restriction**: All peers must be connected within a single subnet, ensuring all users are within the same local network.
    
- **Deployment with Docker**:
    
    - **Docker Compose** can be used to orchestrate all containers (system admin, strong peers, and user peers).
        
    - Each container will be connected to the same virtual network to ensure low-latency communication between peers.
        
    - The containers can be deployed in a cloud environment or on-premise as long as they are within the same subnet.
        

---

### **Workflow**:

1. **Admin Login**:
    
    - The admin logs in through the web interface, which authenticates via the backend (Node.js/Express).
        
    - Admin promotes or demotes peers as needed and manages system settings.
        
2. **User Login**:
    
    - Users log in via the React frontend.
        
    - They can create new notes, edit their own notes, or request to edit someone else's note.
        
3. **Note Creation**:
    
    - A user creates a new note.
        
    - The note is replicated to the strong peers, ensuring availability and consistency.
        
4. **Note Editing**:
    
    - A user requests to edit a note. If the note is not theirs, they send an access request to the note owner.
        
    - If granted, the user can edit the note. The strong peers ensure that all changes are consistent and are replicated across the network.
        
5. **Replication and Consistency**:
    
    - The strong peers replicate all changes to other strong peers, ensuring consistency and fault tolerance. In case of a peer failure, another strong peer is elected, and the data is recovered.
        

---

### **Deployment**:

- **Docker**:
    
    - Use Docker containers for each component (system admin, strong peers, user peers, and backend services).
        
    - The system admin can manage the deployment and scaling of peers.
        
    - **Docker Compose** will be used to manage container orchestration in a single subnet.
        

---

### **Summary**:

- **System Admin**: Oversees deployment, authentication, and peer management.
    
- **Strong Peers**: Maintain consistency and replication of notes.
    
- **User Peers**: Create and edit notes with appropriate permissions.
    
- **Subnet**: All users and peers must be on a single subnet for efficient communication.
    
- **P2P Communication**: WebRTC or WebSockets for real-time updates and synchronization.
    
- **Docker**: For containerization and deployment of the system.
    

This architecture leverages the P2P structure for consistency, while also ensuring fault tolerance and access control in a real-time, highly interactive environment.