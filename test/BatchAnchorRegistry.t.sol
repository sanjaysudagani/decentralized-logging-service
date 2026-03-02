// SPDX-License-Identifier: MIT
pragma solidity ^0.8.26;

import {BatchAnchorRegistry} from "../src/BatchAnchorRegistry.sol";

contract BatchAnchorCaller {
    function tryAnchor(
        BatchAnchorRegistry registry,
        string memory batchId,
        bytes32 merkleRoot,
        uint256 eventCount,
        string memory uri
    ) external returns (bool) {
        (bool success, ) = address(registry).call(
            abi.encodeCall(
                BatchAnchorRegistry.anchorBatch,
                (batchId, merkleRoot, eventCount, uri)
            )
        );
        return success;
    }
}

contract BatchAnchorRegistryTest {
    BatchAnchorRegistry internal registry;
    BatchAnchorCaller internal caller;

    function setUp() public {
        registry = new BatchAnchorRegistry(address(this));
        caller = new BatchAnchorCaller();
    }

    function testAnchorBatchStoresRecord() public {
        registry.anchorBatch(
            "batch-001",
            bytes32(uint256(0x1234)),
            3,
            "ipfs://batch-001"
        );

        BatchAnchorRegistry.BatchRecord memory record = registry.getBatch("batch-001");
        assert(record.merkleRoot == bytes32(uint256(0x1234)));
        assert(record.eventCount == 3);
        assert(record.anchoredAt > 0);
        assert(
            keccak256(bytes(record.uri)) == keccak256(bytes("ipfs://batch-001"))
        );
    }

    function testDuplicateBatchReverts() public {
        registry.anchorBatch(
            "batch-001",
            bytes32(uint256(0x1234)),
            3,
            "ipfs://batch-001"
        );

        (bool success, ) = address(registry).call(
            abi.encodeCall(
                BatchAnchorRegistry.anchorBatch,
                ("batch-001", bytes32(uint256(0x1234)), 3, "ipfs://batch-001")
            )
        );
        assert(!success);
    }

    function testNonOwnerCannotAnchor() public {
        bool success = caller.tryAnchor(
            registry,
            "batch-002",
            bytes32(uint256(0x9999)),
            2,
            "ipfs://batch-002"
        );
        assert(!success);
    }
}
