## ReadFiller

Benchmark pipeline for evaluating how well an LLM can reconstruct hidden Java code.

### Setup
- Create a virtual env and install dependencies: `pip install -r requirements.txt`
- Set `OPENAI_API_KEY` in your environment.
- The tree-sitter Java parser is built on demand to `build/java.so` when `src/compare.py` runs, so you don't need to check in compiled binaries.

### Usage
- Evaluate the MBJP dataset: `python main.py dataset mbjp --model gpt4.1nano`
- Update `data/readability_dataset.json` with any additional samples you want to test.
