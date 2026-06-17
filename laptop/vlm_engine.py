# Import base64 module to decode frame data
import base64
# Import io to manipulate image byte streams
import io
# Import logging library to record status
import logging
# Import threading module to handle model loading lock
import threading
# Import Image utility from Pillow library
from PIL import Image

# Get the server logger instance
logger = logging.getLogger("WaifuServer")

# Class definition encapsulation vision model description functions
class VLMEngine:
    # Constructor setting parameters and launching background loader
    def __init__(self, vlm_enabled=False, model_id="vikhyatk/moondream2"):
        self.model_id = model_id
        # Use a pinned revision that is known to be stable
        self.revision = "2024-08-26"
        self.vlm_enabled = vlm_enabled
        self.model = None
        self.tokenizer = None
        self._lock = threading.Lock()
        self._load_error = None
        
        # Set status based on activation parameter
        if not self.vlm_enabled:
            self.status = "disabled"
            logger.info("VLM is disabled in configuration.")
        else:
            self.status = "loading"
            # Launch loader thread
            self.trigger_loading()

    # Launch model loading on a separate thread to keep startup fast
    def trigger_loading(self):
        """Launches the model loading in a background thread."""
        logger.info("Triggering VLM model loading in background thread...")
        thread = threading.Thread(target=self._load_model_internal, daemon=True)
        thread.start()

    # Load model and tokenizer instances into system RAM/VRAM
    def _load_model_internal(self):
        try:
            # Import transformers and torch locally so we only load them if VLM is enabled
            logger.info("VLM: Importing transformers libraries...")
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch
            
            logger.info(f"VLM: Loading model {self.model_id} (revision={self.revision})...")
            
            # Select target hardware device (CUDA GPU or CPU)
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"VLM: Using device: {device}")
            
            # Load causal LM model from huggingface hub
            model = AutoModelForCausalLM.from_pretrained(
                self.model_id, 
                trust_remote_code=True, 
                revision=self.revision,
                torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            )
            # Transfer model parameters to selected target device
            model = model.to(device)
            # Put model in evaluation mode
            model.eval()
            
            # Load matching tokenizer instance
            tokenizer = AutoTokenizer.from_pretrained(
                self.model_id,
                revision=self.revision,
                trust_remote_code=True
            )
            
            # Assign properties thread-safely
            with self._lock:
                self.model = model
                self.tokenizer = tokenizer
                self._load_error = None
                self.status = "ready"
            logger.info("VLM: Local VLM initialized successfully and ready.")
        # Catch import issues
        except ImportError as e:
            error_msg = f"VLM dependencies not installed (transformers/torch). Error: {e}"
            logger.error(f"VLM: {error_msg}")
            with self._lock:
                self._load_error = error_msg
                self.status = "failed"
        # Catch other errors
        except Exception as e:
            error_msg = str(e)
            logger.error(f"VLM: Failed to initialize VLM: {error_msg}", exc_info=True)
            with self._lock:
                self._load_error = error_msg
                self.status = "failed"

    # Analyze base64 image frame using Moondream VLM
    def describe_frame(self, base64_jpeg: str) -> str:
        """Describe an image frame using the loaded VLM model."""
        with self._lock:
            # Return empty string if disabled
            if not self.vlm_enabled:
                return ""
            # Skip if still loading model
            if self.status == "loading":
                logger.debug("VLM frame received, but VLM is still loading. Skipping description.")
                return ""
            # Return empty if model failed to load
            if self.status == "failed":
                logger.warning(f"VLM is in failed state (error: {self._load_error}). Skipping description.")
                return ""
            # Sanity check matching references
            if self.status != "ready" or self.model is None or self.tokenizer is None:
                logger.error("VLM status is ready but model/tokenizer is None. Marking as failed.")
                self.status = "failed"
                return ""
                
            # Copy references to thread-local variables
            model = self.model
            tokenizer = self.tokenizer

        # Skip description if image string is empty
        if not base64_jpeg:
            return ""

        try:
            # Decode base64 image representation to binary array
            image_bytes = base64.b64decode(base64_jpeg)
            # Parse binary array using PIL Image helper
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            
            # Encode image into model features
            enc_image = model.encode_image(image)
            # Generate descriptive response to static question prompt
            description = model.answer_question(
                enc_image,
                "Describe the user and their surroundings briefly.",
                tokenizer
            )
            return description.strip() if description else ""
        # Handle API mismatch on newer moondream versions
        except AttributeError as e:
            logger.warning(f"VLM: moondream2 API mismatch ({e}). Trying alternative API...")
            try:
                # Fallback to direct model query call
                result = model.query(image, "Describe the user and their surroundings briefly.")
                if isinstance(result, dict):
                    return str(result.get("answer", "")).strip()
                return str(result).strip()
            except Exception as e2:
                # Mark VLM status as failed if fallback query method also throws
                logger.error(f"VLM: Alternative API also failed: {e2}")
                with self._lock:
                    self.status = "failed"
                    self._load_error = f"API mismatch: {e2}"
                return ""
        # Handle decoding or model execution exceptions
        except Exception as e:
            logger.error(f"VLM: Error describing frame: {e}", exc_info=True)
            return ""
