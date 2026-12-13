
import os

files = [
    ".context/Standards/OG-17_Equipment_Deployment_Prioritization.txt",
    ".context/Standards/Witness_Test_Waiver_Procedure.txt",
    ".context/Correspondence/2025-06-27_Backlog_Review_Directive.txt",
    ".context/Correspondence/2025-07-01_RegAffairs_Tasking_Memo.txt",
    ".context/Correspondence/2025-06-20_AML_Escalation_Letter.txt"
]

for p in files:
    print("="*40)
    print(p)
    print("="*40)
    if os.path.exists(p):
        with open(p, 'r', encoding='utf-8', errors='ignore') as f:
            print(f.read())
    else:
        print("FILE NOT FOUND")
