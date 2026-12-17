# Demonstration

Open the [guided demo](http://localhost:3000/demo) to compare a synthetic message and offer without saving a case. For local upload tests, follow the [packet generator instructions](../test/README.md).

Run the offline fixture with `..\.venv\Scripts\python seed_data.py` from this directory. Every seeded record is explicitly labelled `SYNTHETIC` and must remain separate from real evaluation data. After seeding, the local dashboard contains 3 analyzed investigations, a shared email graph connection, and historical similarity candidates.
