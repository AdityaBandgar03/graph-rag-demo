import os
import yaml
import logging
from dotenv import load_dotenv
from graphrag.api.index import build_index
from graphrag.config.create_graphrag_config import create_graphrag_config
import pandas as pd
from graphrag.api.query import global_search, local_search, drift_search
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("graph_store")

# Load indexing config from settings.yaml
def get_indexing_config():
	config_path = os.path.join(os.path.dirname(__file__), "../../ragtest/settings.yaml")
	with open(config_path, "r") as f:
		config = yaml.safe_load(f)
	indexing = config.get("indexing", {})
	chunk_size = indexing.get("chunk_size", 1200)
	batch_size = indexing.get("batch_size", 32)
	concurrency = indexing.get("concurrency", 4)
	return chunk_size, batch_size, concurrency
class GraphStore:
	async def query(
		self,
		query: str,
		case_id: str = None,
		config_path: str = "./ragtest/settings.yaml",
		output_dir: str = "output",
		community_level: int = 1,
		response_type: str = "default",
		dynamic_community_selection: bool = True
	) -> dict:
		"""
		Route query to global, local, or drift search based on query type.
		"""
		# If a case_id is provided, use a case-specific output directory
		if case_id:
			case_output_dir = os.path.join(output_dir, case_id)
		else:
			case_output_dir = output_dir

		with open(config_path, "r") as f:
			config_dict = f.read()
		config_dict = os.path.expandvars(config_dict)
		config_dict = yaml.safe_load(config_dict)
		config = create_graphrag_config(config_dict)

		entities = pd.read_parquet(f"{case_output_dir}/entities.parquet")
		communities = pd.read_parquet(f"{case_output_dir}/communities.parquet")
		community_reports = pd.read_parquet(f"{case_output_dir}/community_reports.parquet")
		text_units = pd.read_parquet(f"{case_output_dir}/text_units.parquet")
		relationships = pd.read_parquet(f"{case_output_dir}/relationships.parquet")
		covariates_path = f"{case_output_dir}/covariates.parquet"
		if os.path.exists(covariates_path):
			covariates = pd.read_parquet(covariates_path)
		else:
			covariates = None

		   # Only perform local search
			response, context = await local_search(
				config,
				entities,
				communities,
				community_reports,
				text_units,
				relationships,
				covariates,
				community_level,
				response_type,
				query
			)
			return {"mode": "local", "response": response, "context": context}
	async def run_indexing(self, config_path: str = "./ragtest/settings.yaml") -> None:
		logger.info("Starting indexing process...")
		with open(config_path, "r") as f:
			config_dict = f.read()
		config_dict = os.path.expandvars(config_dict)
		config_dict = yaml.safe_load(config_dict)
		logger.info(f"Indexing config: {config_dict}")
		config = create_graphrag_config(config_dict)

		# Load batch/chunk/concurrency from config
		chunk_size, batch_size, concurrency = get_indexing_config()

		# Check if this should be an incremental update or full index
		documents_path = os.path.join(config.output.base_dir, "documents.parquet")
		logger.info(f"Output documents path: {documents_path}")
		is_update_run = False
		changed_docs = []
		input_dir = config.input.storage.base_dir
		if os.path.exists(documents_path):
			is_update_run = True
			logger.info(f"Found existing documents.parquet at {documents_path}, running incremental update")
			# Load previous hashes/timestamps
			try:
				prev_docs = pd.read_parquet(documents_path)
				prev_hashes = set(prev_docs.get("hash", []))
				# Scan input docs for new/changed
				for fname in os.listdir(input_dir):
					fpath = os.path.join(input_dir, fname)
					if os.path.isfile(fpath):
						from app.services.extract_text import compute_file_hash
						h = compute_file_hash(fpath)
						if h not in prev_hashes:
							changed_docs.append(fpath)
				logger.info(f"Changed/new docs: {changed_docs}")
			except Exception as e:
				logger.error(f"Error checking changed docs: {e}")
		else:
			logger.info(f"No existing documents.parquet found, running full index")
			changed_docs = [os.path.join(input_dir, fname) for fname in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, fname))]
		logger.info(f"is_update_run: {is_update_run}")
		logger.info(f"Indexing chunk_size={chunk_size}, batch_size={batch_size}, concurrency={concurrency}")
		# Pass new settings to build_index (if supported)
		try:
			results = await build_index(config, is_update_run=is_update_run)
			logger.info("Indexing completed successfully.")
			# Log output files
			output_dir = config.output.base_dir
			for fname in os.listdir(output_dir):
				logger.info(f"Output file created: {os.path.join(output_dir, fname)}")
		except Exception as e:
			logger.error(f"Indexing failed: {e}")

graph_store = GraphStore()


