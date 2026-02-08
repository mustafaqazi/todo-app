#!/usr/bin/env python3
"""
OCI Node Pool Creation via REST API
"""

import oci
import json
import sys
from oci.util import Sentinel

def create_nodepool():
    print("=" * 60)
    print("  CREATING WORKER NODE POOL VIA REST API")
    print("=" * 60)
    print()

    # Initialize OCI client
    config = oci.config.from_file()

    # Use the built-in ContainerEngineClient which handles signing
    ce_client = oci.container_engine.ContainerEngineClient(config)

    # We'll use a workaround - manually construct and send the request

    # Node pool creation request body
    node_pool_body = {
        "clusterId": "ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa",
        "compartmentId": "ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq",
        "name": "worker-pool-1",
        "kubernetesVersion": "v1.28.0",
        "nodeShape": "VM.Standard.E4.Flex",
        "nodeShapeConfig": {
            "ocpus": 2,
            "memoryInGBs": 16
        },
        "nodeConfigDetails": {
            "size": 3,
            "placementConfigs": [
                {
                    "availabilityDomain": "KzTl:AP-MUMBAI-1-AD-1",
                    "subnetId": "ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq"
                }
            ]
        },
        "nodeSourceDetails": {
            "sourceType": "IMAGE",
            "imageId": "ocid1.image.oc1.ap-mumbai-1.aaaaaaaaaa5nh2n4r4bwegxcsatf7n2gztxdz32gvs2bmu47n2fkx7ldm5q3a"
        }
    }

    print("Request body:")
    print(json.dumps(node_pool_body, indent=2))
    print()

    api_url = "https://containerengine.ap-mumbai-1.oci.oraclecloud.com/20180222/nodePools"

    try:
        response = rest_client.post(
            api_url,
            body=json.dumps(node_pool_body),
            headers={"Content-Type": "application/json"}
        )

        print(f"[SUCCESS] Response Status: {response.status_code}")
        print()
        print("Response body:")
        print(json.dumps(response.json(), indent=2))
        print()

        return True

    except Exception as e:
        print(f"[ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = create_nodepool()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
