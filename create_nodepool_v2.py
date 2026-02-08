#!/usr/bin/env python3
"""
OCI Node Pool Creation - Simplified approach
"""

import oci
import json
import sys

def create_nodepool():
    print("=" * 60)
    print("  CREATING WORKER NODE POOL")
    print("=" * 60)
    print()

    # Initialize OCI client
    config = oci.config.from_file()
    ce_client = oci.container_engine.ContainerEngineClient(config)

    # Node pool creation request body
    node_pool_request = {
        "cluster_id": "ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa",
        "compartment_id": "ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq",
        "name": "worker-pool-1",
        "kubernetes_version": "v1.28.0",
        "node_shape": "VM.Standard.E4.Flex",
        "node_shape_config": {
            "ocpus": 2,
            "memory_in_gbs": 16
        },
        "node_config_details": {
            "size": 3,
            "placement_configs": [
                {
                    "availability_domain": "KzTl:AP-MUMBAI-1-AD-1",
                    "subnet_id": "ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq"
                }
            ]
        },
        "node_source_details": {
            "source_type": "IMAGE",
            "image_id": "ocid1.image.oc1.ap-mumbai-1.aaaaaaaaaa5nh2n4r4bwegxcsatf7n2gztxdz32gvs2bmu47n2fkx7ldm5q3a"
        }
    }

    print("Request body:")
    print(json.dumps(node_pool_request, indent=2))
    print()

    try:
        # Use the low-level client call
        response = ce_client.create_node_pool_with_details(node_pool_request)

        print("[SUCCESS] Node pool creation request submitted!")
        print()
        print(f"Response headers: {response.headers}")
        print()

        return True

    except Exception as e:
        print(f"[ERROR] {str(e)}")
        if hasattr(e, 'details'):
            print(f"Details: {e.details}")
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
