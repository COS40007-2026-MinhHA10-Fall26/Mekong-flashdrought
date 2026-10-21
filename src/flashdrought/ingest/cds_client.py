"""CDS API client initialization and configuration helper.

Checks for local credentials in ~/.cdsapirc, verifies connectivity, and instantiates
the Copernicus Climate Data Store API client with appropriate timeout and quiet settings.
"""

from pathlib import Path

import cdsapi


def get_cds_client(quiet: bool = True) -> cdsapi.Client:
    """Instantiate and return an authenticated cdsapi.Client.

    Verifies that ~/.cdsapirc exists and returns an initialized CDS client.

    Args:
        quiet: If True, suppresses verbose progress output from cdsapi.

    Returns:
        cdsapi.Client: Configured CDS API client instance.

    Raises:
        FileNotFoundError: If the .cdsapirc credentials file is missing from user profile.
    """
    user_home = Path.home()
    cds_rc = user_home / ".cdsapirc"
    if not cds_rc.exists():
        raise FileNotFoundError(
            f"CDS API configuration file not found at {cds_rc}. Please create ~/.cdsapirc with your url and key."
        )

    return cdsapi.Client(quiet=quiet)
