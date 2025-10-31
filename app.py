import time
import sqlite3
from flask import Flask, request, jsonify
import requests
import os
import json
import threading
from functools import wraps
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# List of peers (will be set via environment variables for each container)
PEERS = [p.strip() for p in os.environ.get("PEERS", "").split(",") if p.strip()]

# Thread-safe database access
db_lock = threading.Lock()

def get_db_connection():
    """Create a database connection with WAL mode for better concurrency"""
    conn = sqlite3.connect('notes.db', timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    """Initialize database with notes and replication queue tables"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Notes table
    c.execute('''CREATE TABLE IF NOT EXISTS notes 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  content TEXT, 
                  timestamp REAL, 
                  version INTEGER, 
                  deleted INTEGER)''')
    
    # Replication queue for failed operations
    c.execute('''CREATE TABLE IF NOT EXISTS replication_queue
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  peer TEXT, 
                  endpoint TEXT, 
                  method TEXT, 
                  data TEXT, 
                  retry_count INTEGER DEFAULT 0,
                  created_at REAL,
                  last_retry_at REAL)''')
    
    # Create indexes for better performance
    c.execute('''CREATE INDEX IF NOT EXISTS idx_notes_timestamp ON notes(timestamp)''')
    c.execute('''CREATE INDEX IF NOT EXISTS idx_queue_retry ON replication_queue(retry_count)''')
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

def retry_with_backoff(max_retries=3, initial_delay=1, timeout=5):
    """Decorator for retrying operations with exponential backoff"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except requests.exceptions.RequestException as e:
                    last_exception = e
                    if attempt == max_retries - 1:
                        logger.warning(f"Failed after {max_retries} attempts: {e}")
                        raise
                    logger.debug(f"Attempt {attempt + 1} failed, retrying in {delay}s: {e}")
                    time.sleep(delay)
                    delay *= 2  # Exponential backoff
                except Exception as e:
                    logger.error(f"Unexpected error in {func.__name__}: {e}")
                    raise
            
            if last_exception:
                raise last_exception
        return wrapper
    return decorator

@retry_with_backoff(max_retries=3, timeout=5)
def replicate_to_peer(peer, endpoint, method, data):
    """Replicate an operation to a peer with retry logic"""
    url = f"{peer}{endpoint}"
    
    if method == "POST":
        response = requests.post(url, json=data, timeout=5)
    elif method == "PUT":
        response = requests.put(url, json=data, timeout=5)
    elif method == "DELETE":
        response = requests.delete(url, json=data, timeout=5)
    else:
        raise ValueError(f"Unsupported HTTP method: {method}")
    
    response.raise_for_status()
    return response

def queue_failed_replication(peer, endpoint, method, data):
    """Queue a failed replication for later retry"""
    try:
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("""INSERT INTO replication_queue 
                        (peer, endpoint, method, data, created_at, last_retry_at) 
                        VALUES (?, ?, ?, ?, ?, ?)""",
                     (peer, endpoint, method, json.dumps(data), time.time(), time.time()))
            conn.commit()
            conn.close()
            logger.info(f"Queued failed replication to {peer}{endpoint}")
    except Exception as e:
        logger.error(f"Failed to queue replication: {e}")

def replicate_to_all_peers(endpoint, method, data):
    """Replicate an operation to all peers, queuing failures"""
    for peer in PEERS:
        try:
            replicate_to_peer(peer, endpoint, method, data)
            logger.debug(f"Successfully replicated to {peer}")
        except Exception as e:
            logger.warning(f"Failed to replicate to {peer}: {e}")
            queue_failed_replication(peer, endpoint, method, data)

def background_sync_worker():
    """Background worker to retry failed replications"""
    logger.info("Background sync worker started")
    
    while True:
        try:
            time.sleep(30)  # Check every 30 seconds
            
            with db_lock:
                conn = get_db_connection()
                c = conn.cursor()
                
                # Get operations with retry_count < 5 and not retried in last 60 seconds
                c.execute("""SELECT id, peer, endpoint, method, data, retry_count 
                            FROM replication_queue 
                            WHERE retry_count < 5 
                            AND (last_retry_at IS NULL OR last_retry_at < ?)
                            ORDER BY created_at ASC
                            LIMIT 10""", 
                         (time.time() - 60,))
                failed_ops = c.fetchall()
                conn.close()
            
            if failed_ops:
                logger.info(f"Processing {len(failed_ops)} queued replications")
            
            for op_id, peer, endpoint, method, data_str, retry_count in failed_ops:
                try:
                    data = json.loads(data_str)
                    replicate_to_peer(peer, endpoint, method, data)
                    
                    # Success - remove from queue
                    with db_lock:
                        conn = get_db_connection()
                        c = conn.cursor()
                        c.execute("DELETE FROM replication_queue WHERE id=?", (op_id,))
                        conn.commit()
                        conn.close()
                    
                    logger.info(f"Successfully processed queued replication {op_id}")
                    
                except Exception as e:
                    # Failed again - increment retry count
                    with db_lock:
                        conn = get_db_connection()
                        c = conn.cursor()
                        c.execute("""UPDATE replication_queue 
                                    SET retry_count=retry_count+1, last_retry_at=? 
                                    WHERE id=?""", 
                                 (time.time(), op_id))
                        conn.commit()
                        conn.close()
                    
                    logger.warning(f"Retry {retry_count + 1} failed for operation {op_id}: {e}")
            
            # Clean up old failed operations (older than 24 hours with 5+ retries)
            with db_lock:
                conn = get_db_connection()
                c = conn.cursor()
                c.execute("""DELETE FROM replication_queue 
                            WHERE retry_count >= 5 
                            AND created_at < ?""", 
                         (time.time() - 86400,))
                deleted = c.rowcount
                if deleted > 0:
                    logger.info(f"Cleaned up {deleted} old failed operations")
                conn.commit()
                conn.close()
                
        except Exception as e:
            logger.error(f"Error in background sync worker: {e}")

# API Endpoints

@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint for monitoring"""
    try:
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM notes WHERE deleted=0")
            active_notes = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM replication_queue")
            queued_ops = c.fetchone()[0]
            conn.close()
        
        return jsonify({
            "status": "healthy",
            "active_notes": active_notes,
            "queued_replications": queued_ops,
            "peers": len(PEERS)
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 503

@app.route("/notes", methods=["GET"])
def get_notes():
    """Get all non-deleted notes"""
    try:
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("""SELECT id, content, timestamp, version, deleted 
                        FROM notes 
                        ORDER BY timestamp DESC""")
            notes = c.fetchall()
            conn.close()
        
        return jsonify(notes)
    except Exception as e:
        logger.error(f"Error getting notes: {e}")
        return jsonify({"error": "Failed to retrieve notes"}), 500

@app.route("/notes", methods=["POST"])
def add_note():
    """Add a new note"""
    try:
        data = request.json
        content = data.get("content")
        
        if not content:
            return jsonify({"error": "Content is required"}), 400
        
        timestamp = time.time()
        
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("""INSERT INTO notes (content, timestamp, version, deleted) 
                        VALUES (?, ?, 1, 0)""", 
                     (content, timestamp))
            note_id = c.lastrowid
            conn.commit()
            conn.close()
        
        logger.info(f"Created note {note_id}")
        
        # Replicate to peers asynchronously
        replication_data = {
            "id": note_id,
            "content": content,
            "timestamp": timestamp,
            "version": 1,
            "deleted": 0
        }
        threading.Thread(
            target=replicate_to_all_peers,
            args=("/replicate", "POST", replication_data),
            daemon=True
        ).start()
        
        return jsonify({"status": "success", "id": note_id}), 201
        
    except Exception as e:
        logger.error(f"Error adding note: {e}")
        return jsonify({"error": "Failed to add note"}), 500

@app.route("/notes/<int:note_id>", methods=["PUT"])
def edit_note(note_id):
    """Edit an existing note"""
    try:
        data = request.json
        new_content = data.get("content")
        
        if not new_content:
            return jsonify({"error": "Content is required"}), 400
        
        timestamp = time.time()
        
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            
            # Check if note exists
            c.execute("SELECT id FROM notes WHERE id=?", (note_id,))
            if not c.fetchone():
                conn.close()
                return jsonify({"error": "Note not found"}), 404
            
            c.execute("""UPDATE notes 
                        SET content=?, timestamp=?, version=version+1 
                        WHERE id=?""", 
                     (new_content, timestamp, note_id))
            conn.commit()
            conn.close()
        
        logger.info(f"Updated note {note_id}")
        
        # Replicate to peers asynchronously
        replication_data = {
            "content": new_content,
            "timestamp": timestamp
        }
        threading.Thread(
            target=replicate_to_all_peers,
            args=(f"/replicate/{note_id}", "PUT", replication_data),
            daemon=True
        ).start()
        
        return jsonify({"status": "updated"})
        
    except Exception as e:
        logger.error(f"Error updating note {note_id}: {e}")
        return jsonify({"error": "Failed to update note"}), 500

@app.route("/notes/<int:note_id>", methods=["DELETE"])
def delete_note(note_id):
    """Soft delete a note"""
    try:
        timestamp = time.time()
        
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            
            # Check if note exists
            c.execute("SELECT id FROM notes WHERE id=?", (note_id,))
            if not c.fetchone():
                conn.close()
                return jsonify({"error": "Note not found"}), 404
            
            c.execute("""UPDATE notes 
                        SET deleted=1, timestamp=? 
                        WHERE id=?""", 
                     (timestamp, note_id))
            conn.commit()
            conn.close()
        
        logger.info(f"Deleted note {note_id}")
        
        # Replicate to peers asynchronously
        replication_data = {"timestamp": timestamp}
        threading.Thread(
            target=replicate_to_all_peers,
            args=(f"/replicate/{note_id}", "DELETE", replication_data),
            daemon=True
        ).start()
        
        return jsonify({"status": "deleted"})
        
    except Exception as e:
        logger.error(f"Error deleting note {note_id}: {e}")
        return jsonify({"error": "Failed to delete note"}), 500

@app.route("/replicate", methods=["POST"])
def replicate_note_post():
    """Receive a new note from a peer"""
    try:
        data = request.json
        note_id = data["id"]
        content = data["content"]
        timestamp = data["timestamp"]
        version = data["version"]
        deleted = data["deleted"]
        
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT version, timestamp FROM notes WHERE id=?", (note_id,))
            result = c.fetchone()
            
            if result:
                local_version, local_timestamp = result
                # Accept if newer version, or same version but newer timestamp (LWW)
                if version > local_version or (version == local_version and timestamp > local_timestamp):
                    c.execute("""UPDATE notes 
                                SET content=?, timestamp=?, version=?, deleted=? 
                                WHERE id=?""", 
                             (content, timestamp, version, deleted, note_id))
                    logger.info(f"Updated replicated note {note_id} (v{version})")
                else:
                    logger.debug(f"Ignored older replication for note {note_id}")
            else:
                c.execute("""INSERT INTO notes (id, content, timestamp, version, deleted) 
                            VALUES (?, ?, ?, ?, ?)""",
                         (note_id, content, timestamp, version, deleted))
                logger.info(f"Inserted replicated note {note_id}")
            
            conn.commit()
            conn.close()
        
        return jsonify({"status": "replicated"})
        
    except Exception as e:
        logger.error(f"Error in replication POST: {e}")
        return jsonify({"error": "Replication failed"}), 500

@app.route("/replicate/<int:note_id>", methods=["PUT", "DELETE"])
def replicate_note_put_delete(note_id):
    """Receive an update or delete from a peer"""
    try:
        data = request.json
        
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT version, timestamp FROM notes WHERE id=?", (note_id,))
            result = c.fetchone()
            
            if request.method == "PUT":
                content = data["content"]
                timestamp = data["timestamp"]
                
                if result:
                    local_version, local_timestamp = result
                    # Only update if timestamp is newer
                    if timestamp > local_timestamp:
                        c.execute("""UPDATE notes 
                                    SET content=?, timestamp=?, version=version+1 
                                    WHERE id=?""", 
                                 (content, timestamp, note_id))
                        logger.info(f"Updated replicated note {note_id}")
                    else:
                        logger.debug(f"Ignored older PUT replication for note {note_id}")
                else:
                    c.execute("""INSERT INTO notes (id, content, timestamp, version, deleted) 
                                VALUES (?, ?, ?, 1, 0)""",
                             (note_id, content, timestamp))
                    logger.info(f"Inserted replicated note {note_id} from PUT")
                    
            elif request.method == "DELETE":
                timestamp = data["timestamp"]
                
                if result:
                    local_version, local_timestamp = result
                    # Only delete if timestamp is newer
                    if timestamp > local_timestamp:
                        c.execute("""UPDATE notes 
                                    SET deleted=1, timestamp=? 
                                    WHERE id=?""", 
                                 (timestamp, note_id))
                        logger.info(f"Deleted replicated note {note_id}")
                    else:
                        logger.debug(f"Ignored older DELETE replication for note {note_id}")
                else:
                    c.execute("""INSERT INTO notes (id, content, timestamp, version, deleted) 
                                VALUES (?, '', ?, 1, 1)""",
                             (note_id, timestamp))
                    logger.info(f"Inserted deleted note {note_id} from DELETE")
            
            conn.commit()
            conn.close()
        
        return jsonify({"status": "replicated"})
        
    except Exception as e:
        logger.error(f"Error in replication PUT/DELETE: {e}")
        return jsonify({"error": "Replication failed"}), 500

@app.route("/sync", methods=["POST"])
def manual_sync():
    """Manually trigger synchronization"""
    try:
        with db_lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM replication_queue WHERE retry_count < 5")
            pending = c.fetchone()[0]
            conn.close()
        
        if pending > 0:
            threading.Thread(target=background_sync_worker, daemon=True).start()
            return jsonify({"status": "sync triggered", "pending_operations": pending})
        else:
            return jsonify({"status": "no pending operations"})
            
    except Exception as e:
        logger.error(f"Error in manual sync: {e}")
        return jsonify({"error": "Sync failed"}), 500

if __name__ == "__main__":
    init_db()
    
    # Start background sync worker
    sync_thread = threading.Thread(target=background_sync_worker, daemon=True)
    sync_thread.start()
    
    logger.info(f"Starting server with {len(PEERS)} peers: {PEERS}")
    app.run(host="0.0.0.0", port=5000, threaded=True)
