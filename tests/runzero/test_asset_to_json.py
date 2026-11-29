import gzip
import json

import pytest

from runzero.api.imports.assets import _import_assets_into_gzip_jsonl
from runzero.types import ImportAsset


def test_asset_to_json_direct():
    asset = ImportAsset(id="foo123", os="Debian", os_version="123.456")

    result = asset.model_dump_json(by_alias=True)
    result_dict = json.loads(result)

    assert result_dict["id"] == "foo123"
    assert result_dict["os"] == "Debian"
    assert result_dict["osVersion"] == "123.456"
    with pytest.raises(KeyError):
        _ = result_dict["os_version"]


def test_asset_import_jsonl_uses_aliases():
    asset = ImportAsset(id="foo123", os_version="123.456")
    result = gzip.decompress(_import_assets_into_gzip_jsonl([asset])).decode("utf-8")
    assert result.endswith("\n")
    assert json.loads(result)["osVersion"] == "123.456"
