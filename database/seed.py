"""Database schema initializer and demo data seeder for SmartNotes."""

import os
import sys

# Ensure workspace root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from PIL import Image, ImageDraw, ImageFont
from config import Config
from database.db import get_standalone_db, create_user, get_user_by_email, set_note_tags
from ocr.preprocessing import preprocess_image

SAMPLE_NOTES = [
    {
        'title': 'Database Normalization',
        'subject': 'DBMS',
        'topic': 'Normalization',
        'tags': ['Database', 'Normalization', '3NF', 'BCNF'],
        'confidence': 94.2,
        'days_ago': 1,
        'text': """Normalization is the systematic process of organizing data in a relational database to minimize redundancy and eliminate insertion, update, and deletion anomalies.

1NF (First Normal Form):
- Each column must contain atomic (indivisible) values.
- No repeating groups or arrays.

2NF (Second Normal Form):
- Must satisfy 1NF.
- No partial dependency: all non-key attributes must be fully functionally dependent on the entire primary key.

3NF (Third Normal Form):
- Must satisfy 2NF.
- No transitive dependency: non-key attributes must not depend on other non-key attributes. (X -> Y where Y is non-prime).

BCNF (Boyce-Codd Normal Form):
- Stricter version of 3NF. For every functional dependency X -> Y, X must be a super key."""
    },
    {
        'title': 'SQL Joins & Relational Algebra',
        'subject': 'DBMS',
        'topic': 'SQL & Queries',
        'tags': ['SQL', 'Joins', 'DBMS', 'Queries'],
        'confidence': 92.8,
        'days_ago': 2,
        'text': """SQL Joins are used to combine rows from two or more tables based on a related column between them.

1. INNER JOIN:
Returns only the records that have matching values in both tables.
SELECT A.name, B.dept FROM Students A INNER JOIN Departments B ON A.dept_id = B.id;

2. LEFT (OUTER) JOIN:
Returns all records from the left table, and matched records from the right table. Non-matching right rows are NULL.

3. RIGHT (OUTER) JOIN:
Returns all records from the right table and matching records from the left.

4. FULL OUTER JOIN:
Returns all rows when there is a match in either left or right table."""
    },
    {
        'title': 'Stack and Queue Data Structures',
        'subject': 'Data Structures',
        'topic': 'Linear Structures',
        'tags': ['Stack', 'Queue', 'LIFO', 'FIFO', 'DataStructures'],
        'confidence': 95.1,
        'days_ago': 4,
        'text': """Stack and Queue are fundamental linear data structures with distinct element access orders.

STACK (LIFO - Last In First Out):
- Elements are inserted and removed from the same end called TOP.
- Key operations:
  push(x): Insert element on top -> O(1)
  pop(): Remove top element -> O(1)
  peek(): View top element -> O(1)
  isEmpty(): Check if empty -> O(1)
- Applications: Expression evaluation, function call stack, undo/redo mechanisms.

QUEUE (FIFO - First In First Out):
- Insert at REAR, remove from FRONT.
- Key operations:
  enqueue(x): Add element to rear -> O(1)
  dequeue(): Remove element from front -> O(1)
- Applications: CPU process scheduling, printer buffer, Breadth-First Search (BFS)."""
    },
    {
        'title': 'Binary Search Tree & Traversals',
        'subject': 'Data Structures',
        'topic': 'Trees & Traversal',
        'tags': ['BST', 'Tree', 'Traversal', 'Recursion'],
        'confidence': 91.5,
        'days_ago': 6,
        'text': """A Binary Search Tree (BST) is a hierarchical node-based binary tree data structure with the following properties:

1. The left subtree of a node contains only nodes with keys lesser than the node's key.
2. The right subtree contains only nodes with keys greater than the node's key.
3. Both left and right subtrees must also be binary search trees.

Time Complexity:
- Search / Insertion / Deletion:
  Average case: O(log N)
  Worst case (skewed tree): O(N)

Tree Traversals (Depth-First):
- In-Order (Left, Root, Right): Produces sorted ascending order in BST.
- Pre-Order (Root, Left, Right): Used to create copies of trees or prefix expressions.
- Post-Order (Left, Right, Root): Used for node deletion and postfix evaluation."""
    },
    {
        'title': 'Java Exception Handling Architecture',
        'subject': 'Java',
        'topic': 'Exception Handling',
        'tags': ['Java', 'Exceptions', 'TryCatch', 'JVM'],
        'confidence': 93.0,
        'days_ago': 8,
        'text': """Exception handling in Java provides a robust mechanism to handle runtime errors and preserve normal application execution flow.

Throwable Hierarchy:
- java.lang.Throwable
  ├── Error (Out of memory, StackOverflow - non-recoverable)
  └── Exception
      ├── Checked Exceptions (IOException, SQLException - checked at compile time)
      └── Unchecked Exceptions / RuntimeException (NullPointerException, ArithmeticException)

Key Keywords:
- try: Wraps block of code that may throw exceptions.
- catch: Handles specific exception type.
- finally: Always executes regardless of whether an exception occurred (used for resource cleanup).
- throw: Explicitly throws a single exception instance.
- throws: Declares potential exceptions in method signature."""
    },
    {
        'title': 'Python File Handling and Context Managers',
        'subject': 'Python',
        'topic': 'File Handling & I/O',
        'tags': ['Python', 'FileIO', 'ContextManager', 'Programming'],
        'confidence': 96.0,
        'days_ago': 10,
        'text': """Python handles file I/O operations through built-in functions and the context manager protocol.

Standard File Modes:
- 'r': Read only (default)
- 'w': Write (truncates existing content)
- 'a': Append to existing file
- 'b': Binary mode (for images/bytes)

Using Context Manager (with statement):
Ensures file descriptors are automatically closed even if exceptions occur during execution.

with open('notes.txt', 'r', encoding='utf-8') as file:
    for line in file:
        print(line.strip())

Writing to file:
with open('output.log', 'w') as f:
    f.write('Execution successful\\n')"""
    },
    {
        'title': 'Supervised Machine Learning Algorithms',
        'subject': 'AI/ML',
        'topic': 'Supervised Learning',
        'tags': ['MachineLearning', 'Supervised', 'Classification', 'Regression'],
        'confidence': 89.7,
        'days_ago': 12,
        'text': """Supervised Learning uses labeled training datasets to map input features X to desired output target Y.

1. Linear Regression:
Models relationship between scalar response and explanatory variables via linear equation:
Y = wX + b. Minimizes Mean Squared Error (MSE) loss.

2. Logistic Regression:
Used for binary classification tasks. Applies Sigmoid function to map outputs between 0 and 1.
P(Y=1|X) = 1 / (1 + e^(-z))

3. Decision Trees & Random Forest:
Splits data on features maximizing Information Gain or minimizing Gini Impurity. Random Forests ensemble multiple trees to reduce variance and combat overfitting.

4. Support Vector Machines (SVM):
Finds the optimal hyperplane that maximizes margin between classes in n-dimensional space."""
    },
    {
        'title': 'Computer Network OSI & TCP/IP Protocols',
        'subject': 'Computer Networks',
        'topic': 'OSI & TCP/IP',
        'tags': ['Networking', 'OSI', 'TCP', 'UDP', 'Protocols'],
        'confidence': 93.8,
        'days_ago': 14,
        'text': """Network communication models define standard protocols for data transmission across distributed networks.

7 Layers of OSI Model:
1. Physical: Raw bit transmission over physical medium (cables, radio waves).
2. Data Link: Framing, MAC addressing, error detection (Ethernet, Wi-Fi).
3. Network: Logical addressing, packet routing across subnets (IP, ICMP, ARP).
4. Transport: End-to-end host communication, port addressing (TCP, UDP).
5. Session: Establishes, maintains, and synchronizes session dialogs.
6. Presentation: Data format translation, encryption, compression (TLS/SSL).
7. Application: User-facing network services (HTTP, DNS, SMTP, FTP).

TCP vs UDP:
- TCP: Connection-oriented, reliable, guaranteed delivery with 3-way handshake.
- UDP: Connectionless, lightweight, fast, ideal for video streaming and DNS."""
    },
    {
        'title': 'Operating System CPU Scheduling Algorithms',
        'subject': 'Operating Systems',
        'topic': 'CPU Scheduling',
        'tags': ['OperatingSystems', 'CPU', 'Scheduling', 'RoundRobin'],
        'confidence': 94.6,
        'days_ago': 16,
        'text': """CPU Scheduling determines which process in the ready queue is allocated the CPU core for execution.

Key Metrics:
- Turnaround Time = Completion Time - Arrival Time
- Waiting Time = Turnaround Time - Burst Time
- Response Time = Time of first CPU allocation - Arrival Time

Algorithms:
1. First-Come, First-Served (FCFS):
Non-preemptive. Simple queue order, suffers from Convoy Effect.

2. Shortest Job First (SJF):
Selects process with minimum CPU burst. Optimal average waiting time.

3. Round Robin (RR):
Preemptive. Each process gets a fixed time quantum. Prevents starvation and provides excellent interactive responsiveness.

4. Priority Scheduling:
CPU allocated based on highest priority. May cause starvation, solved by Aging technique."""
    },
    {
        'title': 'Data Augmentation in Computer Vision',
        'subject': 'AI/ML',
        'topic': 'Data Preprocessing',
        'tags': ['ComputerVision', 'DataAugmentation', 'DeepLearning', 'CNN'],
        'confidence': 91.2,
        'days_ago': 18,
        'text': """Data Augmentation artificially expands the diversity and size of a training dataset by applying domain-specific transformations without collecting new raw images.

Objectives:
- Reduces deep neural network overfitting.
- Enhances model invariance to scale, rotation, translation, and lighting variations.

Common Transformations:
1. Geometric:
- Random horizontal & vertical flips
- Random rotations (-20° to +20°)
- Random crop and rescale
- Affine shearing and translation

2. Photometric / Color:
- Brightness and contrast jittering
- Hue and saturation adjustments
- Gaussian noise injection
- Cutout / Random erasing of rectangular patches

Result: Convolutional neural networks (CNNs) learn generalized invariant features rather than memorizing training samples."""
    }
]

def _draw_notebook_paper(width, height, margin_x, start_y, line_spacing):
    """Create a blank ruled notebook page image with red margin and blue horizontal lines."""
    img = Image.new('RGB', (width, height), color=(253, 252, 248))
    draw = ImageDraw.Draw(img)
    draw.line([(margin_x, 40), (margin_x, height - 40)], fill=(225, 110, 110), width=2)
    draw.line([(margin_x - 6, 40), (margin_x - 6, height - 40)], fill=(240, 180, 180), width=1)
    for y in range(start_y, height - 60, line_spacing):
        draw.line([(40, y), (width - 40, y)], fill=(210, 225, 240), width=1)
    return img, draw


def _draw_wrapped_body(draw, text, margin_x, start_y, line_spacing, font_body):
    """Wrap and draw body text lines aligned to the notebook ruling."""
    cur_y = start_y - 28
    drawn_lines = 0
    for line in text.split('\n'):
        if drawn_lines > 32:
            break
        if not line.strip():
            cur_y += line_spacing
            drawn_lines += 1
            continue

        buf = []
        for word in line.split():
            buf.append(word)
            if len(" ".join(buf)) > 65:
                buf.pop()
                draw.text((margin_x + 20, cur_y), " ".join(buf), fill=(25, 35, 60), font=font_body)
                cur_y += line_spacing
                drawn_lines += 1
                buf = [word]
                if drawn_lines > 32:
                    break
        if buf and drawn_lines <= 32:
            draw.text((margin_x + 20, cur_y), " ".join(buf), fill=(25, 35, 60), font=font_body)
            cur_y += line_spacing
            drawn_lines += 1


def create_handwritten_sample_image(title, text, output_path):
    """Render a realistic ruled-notebook sample note image and save it as a JPEG."""
    line_spacing, margin_x, start_y = 38, 140, 120
    img, draw = _draw_notebook_paper(1200, 1500, margin_x, start_y, line_spacing)

    try:
        font_title = ImageFont.truetype("arial.ttf", 32)
        font_body = ImageFont.truetype("calibri.ttf", 22)
    except IOError:
        font_title = ImageFont.load_default()
        font_body = font_title

    draw.text((margin_x + 20, 60), title, fill=(20, 30, 70), font=font_title)
    _draw_wrapped_body(draw, text, margin_x, start_y, line_spacing, font_body)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path, "JPEG", quality=92)
    return output_path


def _insert_sample_notes(cursor, conn, user_id):
    """Generate sample images, preprocess them, and insert all demo notes into SQLite."""
    print(f"Seeding {len(SAMPLE_NOTES)} realistic sample notes for demo user...")
    now = datetime.now()

    for idx, item in enumerate(SAMPLE_NOTES):
        safe_title = "".join([c if c.isalnum() else '_' for c in item['title']]).lower()
        orig_path = os.path.join(Config.ORIGINAL_FOLDER, f"sample_{idx+1}_{safe_title}.jpg")
        proc_path = os.path.join(Config.PROCESSED_FOLDER, f"proc_sample_{idx+1}_{safe_title}.jpg")

        create_handwritten_sample_image(item['title'], item['text'], orig_path)
        preprocess_image(orig_path, proc_path, mode='standard')

        note_date = (now - timedelta(days=item['days_ago'])).strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute("""
            INSERT INTO notes (
                user_id, title, subject, topic, original_image_path,
                processed_image_path, extracted_text, ocr_confidence,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, item['title'], item['subject'], item['topic'],
            orig_path, proc_path, item['text'], item['confidence'],
            note_date, note_date
        ))
        set_note_tags(cursor.lastrowid, item['tags'], conn)

    conn.commit()
    print(f"Successfully seeded {len(SAMPLE_NOTES)} sample notes with images.")


def seed_database():
    """Initialize schema and seed the demo account with 10 sample study notes if empty."""
    conn = get_standalone_db()

    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()

    user = get_user_by_email(Config.DEMO_EMAIL, conn)
    if not user:
        pw_hash = generate_password_hash(Config.DEMO_PASSWORD)
        user_id = create_user(Config.DEMO_NAME, Config.DEMO_EMAIL, pw_hash, conn)
        print(f"Created demo user: {Config.DEMO_EMAIL} (ID: {user_id})")
    else:
        user_id = user['id']
        print(f"Demo user already exists: {Config.DEMO_EMAIL} (ID: {user_id})")

    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM notes WHERE user_id = ?", (user_id,))
    existing_count = cursor.fetchone()['cnt']

    if existing_count == 0:
        _insert_sample_notes(cursor, conn, user_id)
    else:
        print(f"Demo user already has {existing_count} notes. Skipping seed.")

    conn.close()

if __name__ == '__main__':
    seed_database()
