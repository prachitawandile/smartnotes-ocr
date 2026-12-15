"""Academic syllabus taxonomy and frequency-based keyword extraction for note organization."""

import re
from collections import Counter

# Standard subject knowledge base with topic mappings and characteristic keywords
SUBJECT_TAXONOMY = {
    'DBMS': {
        'Normalization': ['normalization', '1nf', '2nf', '3nf', 'bcnf', 'redundancy', 'anomaly', 'functional dependency', 'lossless'],
        'SQL & Queries': ['select', 'insert', 'update', 'delete', 'join', 'inner join', 'outer join', 'group by', 'having', 'schema', 'sql'],
        'Transactions & Concurrency': ['acid', 'atomicity', 'consistency', 'isolation', 'durability', 'transaction', 'commit', 'rollback', 'locking', 'deadlock', 'concurrency'],
        'Indexing & Storage': ['b-tree', 'indexing', 'hashing', 'primary key', 'foreign key', 'candidate key', 'clustered index'],
        'General DBMS': ['database', 'rdbms', 'relation', 'tuple', 'attribute', 'entity', 'er diagram', 'cardinality']
    },
    'Data Structures': {
        'Linear Structures': ['stack', 'queue', 'deque', 'fifo', 'lifo', 'push', 'pop', 'enqueue', 'dequeue', 'array', 'linked list', 'doubly linked'],
        'Trees & Traversal': ['tree', 'binary tree', 'binary search tree', 'bst', 'avl', 'root', 'leaf', 'inorder', 'preorder', 'postorder', 'height', 'balance'],
        'Graphs & Algorithms': ['graph', 'vertex', 'edge', 'adjacency matrix', 'bfs', 'dfs', 'dijkstra', 'kruskal', 'prim', 'topological', 'cycle'],
        'Sorting & Searching': ['quicksort', 'mergesort', 'binary search', 'linear search', 'bubble sort', 'time complexity', 'space complexity', 'big o']
    },
    'Java': {
        'OOP Principles': ['encapsulation', 'inheritance', 'polymorphism', 'abstraction', 'class', 'object', 'constructor', 'overloading', 'overriding'],
        'Exception Handling': ['try', 'catch', 'finally', 'throw', 'throws', 'exception', 'runtimeexception', 'nullpointer', 'checked exception'],
        'Collections & Generics': ['arraylist', 'hashmap', 'hashset', 'iterator', 'generics', 'list', 'map', 'set', 'comparator'],
        'Concurrency & JVM': ['multithreading', 'thread', 'runnable', 'synchronization', 'jvm', 'bytecode', 'garbage collection', 'heap']
    },
    'Python': {
        'File Handling & I/O': ['open', 'read', 'write', 'with statement', 'file pointer', 'seek', 'tell', 'readline', 'csv', 'json', 'pickle'],
        'Data Structures & Idioms': ['dictionary', 'list comprehension', 'tuple', 'set', 'lambda', 'generator', 'decorator', 'args', 'kwargs'],
        'Libraries & Scripting': ['numpy', 'pandas', 'matplotlib', 'requests', 'import', 'pip', 'virtualenv', 'script']
    },
    'AI/ML': {
        'Supervised Learning': ['regression', 'classification', 'linear regression', 'logistic regression', 'decision tree', 'random forest', 'svm', 'supervised'],
        'Unsupervised Learning': ['clustering', 'k-means', 'pca', 'dimensionality reduction', 'unsupervised', 'hierarchical'],
        'Deep Learning': ['neural network', 'cnn', 'rnn', 'lstm', 'transformer', 'backpropagation', 'gradient descent', 'loss function', 'activation', 'relu', 'epoch'],
        'Data Preprocessing': ['data augmentation', 'normalization', 'scaling', 'overfitting', 'underfitting', 'train test split', 'cross validation', 'hyperparameter']
    },
    'Computer Networks': {
        'OSI & TCP/IP': ['osi model', 'tcp/ip', 'physical layer', 'data link', 'network layer', 'transport layer', 'application layer', 'packet', 'frame', 'datagram'],
        'Protocols': ['http', 'https', 'tcp', 'udp', 'dns', 'dhcp', 'ftp', 'smtp', 'arp', 'icmp', 'three-way handshake'],
        'Routing & Switching': ['router', 'switch', 'ip address', 'mac address', 'subnet', 'subnet mask', 'cidr', 'routing protocol', 'ospf', 'bgp', 'lan', 'wan']
    },
    'Operating Systems': {
        'CPU Scheduling': ['scheduling', 'fcfs', 'sjf', 'round robin', 'priority scheduling', 'turnaround time', 'waiting time', 'preemptive', 'context switch'],
        'Process Synchronization': ['process', 'thread', 'critical section', 'semaphore', 'mutex', 'race condition', 'peterson', 'deadlock', 'banker algorithm'],
        'Memory Management': ['paging', 'segmentation', 'virtual memory', 'page fault', 'fifo page replacement', 'lru', 'tlb', 'fragmentation']
    }
}

STOPWORDS = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are', 'aren\'t', 'as', 'at',
    'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but', 'by', 'can', 'can\'t', 'cannot',
    'could', 'did', 'do', 'does', 'doing', 'don\'t', 'down', 'during', 'each', 'few', 'for', 'from', 'further',
    'had', 'has', 'have', 'having', 'he', 'her', 'here', 'hers', 'herself', 'him', 'himself', 'his', 'how', 'i',
    'if', 'in', 'into', 'is', 'isn\'t', 'it', 'its', 'itself', 'let\'s', 'me', 'more', 'most', 'mustn\'t', 'my',
    'myself', 'no', 'nor', 'not', 'of', 'off', 'on', 'once', 'only', 'or', 'other', 'ought', 'our', 'ours', 'ourselves',
    'out', 'over', 'own', 'same', 'she', 'should', 'so', 'some', 'such', 'than', 'that', 'the', 'their', 'theirs',
    'them', 'themselves', 'then', 'there', 'these', 'they', 'this', 'those', 'through', 'to', 'too', 'under', 'until',
    'up', 'very', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'while', 'who', 'whom', 'why', 'with', 'would',
    'you', 'your', 'yours', 'yourself', 'yourselves', 'also', 'uses', 'used', 'example', 'note', 'following', 'called'
}

def extract_keywords(text, top_n=6):
    """Extract top descriptive keyword tags from text using frequency and stopword filtering."""
    if not text:
        return []
    # Tokenize words, lowercased
    words = re.findall(r'[a-zA-Z]{3,}', text.lower())
    filtered = [w for w in words if w not in STOPWORDS and len(w) > 2]
    counts = Counter(filtered)
    
    # Return top N keywords formatted as clean tags (e.g. 'normalization', 'database')
    return [word.capitalize() for word, _ in counts.most_common(top_n)]

def _match_taxonomy(lower_text):
    """Score each subject and syllabus topic against keyword occurrences in lowercased text."""
    subject_scores = {}
    topic_scores = {}
    matched_keywords = set()

    for subject, topics in SUBJECT_TAXONOMY.items():
        subject_scores[subject] = 0
        for topic_name, keywords in topics.items():
            t_score = 0
            for kw in keywords:
                count = len(re.findall(r'\b' + re.escape(kw) + r'\b', lower_text))
                if count > 0:
                    # Multi-word phrases carry higher specificity than single words
                    t_score += count * (2 if ' ' in kw else 1)
                    matched_keywords.add(kw.title().replace(' ', ''))
            if t_score > 0:
                topic_scores[(subject, topic_name)] = t_score
                subject_scores[subject] += t_score

    best_subject = 'Other'
    best_topic = 'General Notes'
    if subject_scores and max(subject_scores.values()) > 0:
        best_subject = max(subject_scores, key=subject_scores.get)
        subject_topics = {k: v for k, v in topic_scores.items() if k[0] == best_subject}
        if subject_topics:
            best_topic = max(subject_topics, key=subject_topics.get)[1]

    return best_subject, best_topic, matched_keywords


def suggest_organization(text):
    """Suggest subject, syllabus topic, title hint, and tags from extracted note text."""
    if not text or len(text.strip()) < 10:
        return {
            'suggested_subject': 'Other',
            'suggested_topic': 'General Notes',
            'suggested_tags': ['#Notes', '#General'],
            'title_hint': 'Untitled Note'
        }

    best_subject, best_topic, matched_keywords = _match_taxonomy(text.lower())

    first_line = text.strip().split('\n')[0].strip()
    first_line = re.sub(r'^(title|topic|chapter|notes?)\s*[:\-]\s*', '', first_line, flags=re.IGNORECASE)
    if 3 < len(first_line) < 60:
        title_hint = first_line.title()
    else:
        title_hint = best_topic if best_topic != 'General Notes' else 'Handwritten Note'

    tags = []
    if best_subject != 'Other':
        tags.append(f"#{best_subject.replace('/', '').replace(' ', '')}")
    if best_topic != 'General Notes':
        clean_topic = best_topic.split('&')[0].strip().replace(' ', '')
        tags.append(f"#{clean_topic}")

    for mk in list(matched_keywords)[:4]:
        tag_str = f"#{mk}"
        if tag_str not in tags:
            tags.append(tag_str)

    if len(tags) < 3:
        for kw in extract_keywords(text, top_n=3):
            clean_kw = f"#{kw.replace(' ', '')}"
            if clean_kw not in tags:
                tags.append(clean_kw)

    return {
        'suggested_subject': best_subject,
        'suggested_topic': best_topic,
        'suggested_tags': tags[:5],
        'title_hint': title_hint
    }
