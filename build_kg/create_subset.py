import os
import re

DATA_DIR = "data"
SUBSET_DIR = "data/subset"
TARGET_ENTITIES_COUNT = 250000

# Files to process
FILES = [
    "labels_vi.ttl",
    "instance-types_vi.ttl",
    "mappingbased-literals_vi.ttl",
    "mappingbased-objects_vi.ttl",
    "short-abstracts_vi.ttl"
]

def create_subset():
    if not os.path.exists(SUBSET_DIR):
        os.makedirs(SUBSET_DIR)
        print(f"Created directory: {SUBSET_DIR}")
    
    popular_entities = set()
    
    # We prefer entities that have abstracts as they are usually more complete
    abstracts_file = os.path.join(DATA_DIR, "short-abstracts_vi.ttl")
    
    print(f"Selecting up to {TARGET_ENTITIES_COUNT} entities...")
    
    if os.path.exists(abstracts_file):
        with open(abstracts_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("<"):
                    subject = line.split(" ")[0]
                    # Skip entities starting with percentages or lots of symbols
                    # This helps avoid obscure articles and gets more common ones
                    if subject.count("%") < 2 and not any(c in subject for c in ["!", "$", "&", "'", "("]):
                        popular_entities.add(subject)
                        if len(popular_entities) >= TARGET_ENTITIES_COUNT:
                            break
                            
    # Supplement from labels if needed
    if len(popular_entities) < TARGET_ENTITIES_COUNT:
        labels_file = os.path.join(DATA_DIR, "labels_vi.ttl")
        if os.path.exists(labels_file):
            with open(labels_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("<"):
                        subject = line.split(" ")[0]
                        if subject not in popular_entities:
                            popular_entities.add(subject)
                            if len(popular_entities) >= TARGET_ENTITIES_COUNT:
                                break
                            
    print(f"Collected {len(popular_entities)} base entities. Filtering files...")
    
    for filename in FILES:
        input_path = os.path.join(DATA_DIR, filename)
        output_path = os.path.join(SUBSET_DIR, filename)
        
        if not os.path.exists(input_path):
            print(f"Skipping {filename} (not found)")
            continue
            
        print(f"Processing {filename}...")
        count = 0
        try:
            with open(input_path, "r", encoding="utf-8") as fin, \
                 open(output_path, "w", encoding="utf-8") as fout:
                for line in fin:
                    if line.startswith("<"):
                        subject = line.split(" ")[0]
                        if subject in popular_entities:
                            fout.write(line)
                            count += 1
            print(f"  Wrote {count} triples to {filename}")
        except Exception as e:
            print(f"  Error processing {filename}: {e}")

    print("\nSubset creation completed!")
    # Use ascii to avoid encoding issues on some windows terminals with the path
    print(f"Subset data is available in {SUBSET_DIR}")

if __name__ == "__main__":
    create_subset()
