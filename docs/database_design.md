# Database Design & Schema Documentation: SmartNotes

## 1. Database Philosophy
SmartNotes utilizes **SQLite** for relational data persistence. SQLite provides self-contained, serverless, zero-configuration ACID transactions ideal for student productivity environments, local offline privacy, and straightforward viva demonstrations.

All tables are normalized to 3NF/BCNF standards to eliminate insertion, deletion, and update anomalies.

## 2. Entity-Relationship (ER) Structure

```
+--------------------+           1:N           +--------------------+
|       USERS        |------------------------<|       NOTES        |
+--------------------+                         +--------------------+
| PK  id             |                         | PK  id             |
|     name           |                         | FK  user_id        |
|     email (UQ)     |                         |     title          |
|     password_hash  |                         |     subject        |
|     created_at     |                         |     topic          |
+--------------------+                         |     original_img   |
                                               |     processed_img  |
                                               |     extracted_text |
                                               |     ocr_confidence |
                                               |     created_at     |
                                               |     updated_at     |
                                               +--------------------+
                                                         |
                                                         | 1:N
                                                         v
+--------------------+           M:N           +--------------------+
|        TAGS        |------------------------<|     NOTE_TAGS      |
+--------------------+                         +--------------------+
| PK  id             |                         | PK,FK  note_id     |
|     name (UQ)      |                         | PK,FK  tag_id      |
+--------------------+                         +--------------------+
```

## 3. Table Definitions

### 3.1 `users` Table
Stores authenticated student accounts with salted password hashes.
```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 `notes` Table
Stores the core digitized note attributes, paths to stored images, and full transcribed content.
```sql
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    subject TEXT NOT NULL,
    topic TEXT,
    original_image_path TEXT,
    processed_image_path TEXT,
    extracted_text TEXT NOT NULL,
    ocr_confidence REAL DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### 3.3 `tags` Table
Canonical normalized tag repository.
```sql
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);
```

### 3.4 `note_tags` Table
Associative junction table establishing the many-to-many relationship between notes and tags.
```sql
CREATE TABLE IF NOT EXISTS note_tags (
    note_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    PRIMARY KEY (note_id, tag_id),
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);
```

## 4. Indices for High Performance Search
To ensure sub-second search times across thousands of student notes, dedicated B-Tree indices are maintained:
```sql
CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id);
CREATE INDEX IF NOT EXISTS idx_notes_subject ON notes(subject);
CREATE INDEX IF NOT EXISTS idx_notes_created_at ON notes(created_at);
CREATE INDEX IF NOT EXISTS idx_tags_name ON tags(name);
```

## 5. Security & Isolation Policy
Multi-tenant user isolation is enforced at the query level:
- Every query selecting, modifying, or deleting a note enforces `WHERE user_id = session['user_id']`.
- Foreign key constraints (`PRAGMA foreign_keys = ON;`) ensure cascading deletion of junction records when notes are deleted.
