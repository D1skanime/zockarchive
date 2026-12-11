---
id: 261211-files-tab-panel-height
status: in_progress
---

# Repair Files tab panel height

1. Confirm the reported DOM geometry against the detail and FilesTab layout
   contract without touching data loading or scan paths.
2. Make the FilesTab participate in its panel's intrinsic height while keeping
   the existing responsive mobile layout and file-list controls.
3. Run the allowed focused lint/typecheck/build checks and record the result.
