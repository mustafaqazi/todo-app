#!/usr/bin/env python3
"""
Find valid OKE node images for the region
"""

import oci
import json

def find_oke_images():
    print("=" * 70)
    print("  FINDING VALID OKE NODE POOL IMAGES")
    print("=" * 70)
    print()

    config = oci.config.from_file()
    compute_client = oci.core.ComputeClient(config)
    ce_client = oci.container_engine.ContainerEngineClient(config)

    compartment_id = "ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq"
    cluster_id = "ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
    region = "ap-mumbai-1"

    try:
        print("[STEP 1] Querying cluster details...")
        cluster = ce_client.get_cluster(cluster_id)
        print(f"  Cluster: {cluster.data.name}")
        print(f"  Kubernetes Version: {cluster.data.kubernetes_version}")
        print(f"  VCN: {cluster.data.vcn_id}")
        print()

        print("[STEP 2] Listing compute images (filtering for OKE-compatible)...")
        # List images, filter for Linux images that might work with OKE
        images = compute_client.list_images(
            compartment_id=compartment_id
        )

        oke_compatible = []
        for img in images.data:
            name = img.display_name or ""
            os_name = img.operating_system or ""

            # Filter for Linux images that are likely OKE-compatible
            if any(keyword in name for keyword in ["Oracle-Linux", "Ubuntu", "Linux"]):
                if "aarch64" not in name:  # Prefer x86_64
                    oke_compatible.append({
                        "name": name,
                        "id": img.id,
                        "os": os_name,
                        "lifecycle_state": img.lifecycle_state
                    })

        if oke_compatible:
            print(f"  Found {len(oke_compatible)} potential OKE-compatible images:")
            print()

            # Sort by name to group similar versions
            oke_compatible.sort(key=lambda x: x['name'])

            for i, img in enumerate(oke_compatible[:20], 1):  # Show top 20
                print(f"  {i}. {img['name']}")
                print(f"     ID: {img['id']}")
                print(f"     OS: {img['os']}")
                print()

            print("[RECOMMENDATION]")
            print("Try using one of the Oracle-Linux images above.")
            print("The first few are most recent versions.")
            print()
            print("To create node pool with an image, use:")
            print("  oci ce node-pool create \\")
            print("    --cluster-id <cluster-id> \\")
            print("    --compartment-id <compartment-id> \\")
            print("    --name worker-pool-1 \\")
            print("    --node-shape VM.Standard.E4.Flex \\")
            print("    --node-shape-config '{\"ocpus\":2,\"memoryInGBs\":16}' \\")
            print("    --node-image-id <IMAGE_ID_FROM_LIST_ABOVE> \\")
            print("    --placement-configs '[{\"availabilityDomain\":\"KzTl:AP-MUMBAI-1-AD-1\",\"subnetId\":\"ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq\"}]' \\")
            print("    --size 3 \\")
            print("    --region ap-mumbai-1")
            print()

            return oke_compatible
        else:
            print("  No OKE-compatible images found!")
            return None

    except Exception as e:
        print(f"[ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    find_oke_images()
