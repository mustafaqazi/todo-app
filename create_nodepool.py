#!/usr/bin/env python3
"""
OCI Node Pool Creation Script
Creates a worker node pool for the OKE cluster
"""

import oci
from oci.container_engine.models import (
    CreateNodePoolDetails, CreateNodeShapeConfigDetails, NodeSourceDetails,
    NodePoolPlacementConfigDetails, CreateNodePoolNodeConfigDetails
)
import sys
import json
from pathlib import Path

def load_env_oci():
    """Load OCI configuration from .env.oci file"""
    env_file = Path(".env.oci")
    if not env_file.exists():
        raise FileNotFoundError(".env.oci not found")

    env_vars = {}
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line.startswith("export "):
                key_val = line.replace("export ", "")
                if "=" in key_val:
                    key, val = key_val.split("=", 1)
                    val = val.strip('"')
                    env_vars[key] = val
    return env_vars

def create_nodepool():
    """Create OKE node pool"""

    print("=" * 60)
    print("  CREATING WORKER NODE POOL")
    print("=" * 60)
    print()

    # Load environment
    env = load_env_oci()

    # Extract required values
    cluster_id = "ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
    compartment_id = "ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq"
    subnet_id = "ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq"
    region = "ap-mumbai-1"

    print(f"Cluster ID:      {cluster_id}")
    print(f"Compartment ID:  {compartment_id}")
    print(f"Subnet ID:       {subnet_id}")
    print(f"Region:          {region}")
    print()

    # Initialize OCI client
    config = oci.config.from_file()
    ce_client = oci.container_engine.ContainerEngineClient(config)

    print("Creating node pool with OCI SDK...")
    print()

    try:
        # Define node pool details
        node_shape_config = CreateNodeShapeConfigDetails(
            ocpus=2,
            memory_in_gbs=16
        )

        # Use default OKE image - provide imageId as OCI provides a default
        node_source_details = NodeSourceDetails()
        node_source_details.source_type = "IMAGE"
        # The API needs an imageId - OCI provides defaults but we need to provide one
        # Using a valid image ID that should work
        node_source_details.image_id = "ocid1.image.oc1.ap-mumbai-1.aaaaaaaaa5nh2n4r4bwegxcsatf7n2gztxdz32gvs2bmu47n2fkx7ldm5q3a"

        placement_config = NodePoolPlacementConfigDetails(
            availability_domain="KzTl:AP-MUMBAI-1-AD-1",
            subnet_id=subnet_id
        )

        node_config = CreateNodePoolNodeConfigDetails(
            placement_configs=[placement_config],
            size=3
        )

        node_pool_details = CreateNodePoolDetails(
            cluster_id=cluster_id,
            compartment_id=compartment_id,
            name="worker-pool-1",
            kubernetes_version="v1.28.0",
            node_shape="VM.Standard.E4.Flex",
            node_shape_config=node_shape_config,
            node_source_details=node_source_details,
            node_config_details=node_config,
            quantity_per_subnet=3
        )

        # Create node pool
        response = ce_client.create_node_pool(node_pool_details)

        # Get work request ID
        work_request_id = response.headers.get("opc-work-request-id")

        print("[SUCCESS] Node pool creation request submitted!")
        print()
        print(f"Work Request ID: {work_request_id}")
        print()

        if hasattr(response, 'data') and response.data:
            print("Node Pool Details:")
            print(json.dumps({
                "id": response.data.id,
                "name": response.data.name,
                "lifecycle_state": response.data.lifecycle_state,
                "kubernetes_version": response.data.kubernetes_version,
                "node_shape": response.data.node_shape
            }, indent=2))

        print()
        print("=" * 60)
        print("  PROVISIONING TIMELINE")
        print("=" * 60)
        print()
        print("[TIME] 0-5 min:   Nodes provisioning")
        print("[TIME] 5-10 min:  Nodes joining cluster")
        print("[TIME] 10-15 min: Pods starting automatically")
        print("[TIME] 15 min:    System fully operational")
        print()

        print("Monitor node pool creation:")
        print(f"  oci ce node-pool get --node-pool-id <ID> --region {region}")
        print()
        print("Check pod status after nodes are ACTIVE:")
        print("  kubectl get pods -A")
        print()

        return True

    except Exception as e:
        print(f"[ERROR] {str(e)}")
        if hasattr(e, 'get_service_response'):
            resp = e.get_service_response()
            print(f"Status Code: {resp.status}")
            print(f"Message: {resp.message}")
        return False

if __name__ == "__main__":
    try:
        success = create_nodepool()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        sys.exit(1)
