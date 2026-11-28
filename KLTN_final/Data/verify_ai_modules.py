import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

def main():
    base_dir = 'd:/data/ai_knowledge_modules'
    print("Checking AI Knowledge Modules Directory Structure:\n")

    for root, dirs, files in os.walk(base_dir):
        level = root.replace(base_dir, '').count(os.sep)
        indent = ' ' * 4 * (level)
        print(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 4 * (level + 1)
        for f in files:
            fp = os.path.join(root, f)
            sz = os.path.getsize(fp)
            print(f"{subindent}├── {f} ({sz:,} bytes)")

if __name__ == '__main__':
    main()
