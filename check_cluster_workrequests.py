#!/usr/bin/env python3
"""
Check cluster work requests to find image information
"""

import oci
import json

config = oci.config.from_file()
ce_client = oci.container_engine.ContainerEngineClient(config)

cluster_id = "ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"

print("=" * 70)
print("  CHECKING CLUSTER WORK REQUESTS")
print("=" * 70)
print()

try:
    # Get cluster
    print("[1] Cluster metadata:")
    cluster = ce_client.get_cluster(cluster_id)
    print(f"  Name: {cluster.data.name}")
    print(f"  Kubernetes Version: {cluster.data.kubernetes_version}")
    print(f"  VCN: {cluster.data.vcn_id}")
    print()

    # Check work request history
    print("[2] Checking cluster-level metadata for image hints...")
    print(f"  Cluster metadata: {json.dumps(cluster.data.metadata.__dict__, indent=2, default=str)}")
    print()

    # Try to get work request from the cluster metadata
    if hasattr(cluster.data, 'metadata') and cluster.data.metadata:
        meta = cluster.data.metadata
        if hasattr(meta, 'created_by_work_request_id'):
            wr_id = meta.created_by_work_request_id
            print(f"  Cluster created by work request: {wr_id}")
            print()

            # Try to get work request details
            try:
                print("[3] Querying work request details...")
                # Work requests are typically available via the workrequests client
                # Let's try directly via the container engine client
                print(f"    (Work request details may not be accessible via current client)")
            except Exception as e:
                print(f"    Error: {e}")

    # List any node pools that might already exist (as a reference)
    print("[4] Checking for existing node pools...")
    try:
        node_pools = ce_client.list_node_pools(
            compartment_id="ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq",
            cluster_id=cluster_id
        )
        print(f"  Found {len(node_pools.data)} node pool(s)")
        for np in node_pools.data:
            print(f"    - {np.name}")
            if hasattr(np, 'node_source_details'):
                print(f"      Source: {np.node_source_details}")
            if hasattr(np, 'node_image_name'):
                print(f"      Image Name: {np.node_image_name}")
    except Exception as e:
        print(f"  Error: {e}")

    print()
    print("[CONCLUSION]")
    print("  OKE maintains a curated set of supported images per region.")
    print("  These may be managed centrally by Oracle and not queryable via public API.")
    print()
    print("  RECOMMENDED: Use OCI Console to create the node pool.")
    print("  Console will automatically show supported images for your region.")
    print()

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
