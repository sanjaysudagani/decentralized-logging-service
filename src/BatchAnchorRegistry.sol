// SPDX-License-Identifier: MIT
pragma solidity ^0.8.26;

contract BatchAnchorRegistry {
    struct BatchRecord {
        bytes32 merkleRoot;
        uint256 eventCount;
        uint64 anchoredAt;
        string uri;
    }

    error Unauthorized();
    error EmptyBatchId();
    error EmptyMerkleRoot();
    error ZeroEventCount();
    error BatchAlreadyAnchored(string batchId);
    error ZeroOwner();

    address public owner;
    mapping(bytes32 => BatchRecord) private batches;

    event BatchAnchored(
        bytes32 indexed batchKey,
        bytes32 merkleRoot,
        uint256 eventCount,
        string batchId,
        string uri
    );

    constructor(address initialOwner) {
        if (initialOwner == address(0)) {
            revert ZeroOwner();
        }
        owner = initialOwner;
    }

    modifier onlyOwner() {
        _onlyOwner();
        _;
    }

    function _onlyOwner() internal view {
        if (msg.sender != owner) {
            revert Unauthorized();
        }
    }

    function computeBatchKey(string memory batchId) public pure returns (bytes32) {
        if (bytes(batchId).length == 0) {
            revert EmptyBatchId();
        }
        return keccak256(bytes(batchId));
    }

    function isAnchored(string memory batchId) external view returns (bool) {
        return batches[computeBatchKey(batchId)].anchoredAt != 0;
    }

    function getBatch(
        string memory batchId
    ) external view returns (BatchRecord memory) {
        return batches[computeBatchKey(batchId)];
    }

    function anchorBatch(
        string calldata batchId,
        bytes32 merkleRoot,
        uint256 eventCount,
        string calldata uri
    ) external onlyOwner {
        if (merkleRoot == bytes32(0)) {
            revert EmptyMerkleRoot();
        }
        if (eventCount == 0) {
            revert ZeroEventCount();
        }

        bytes32 batchKey = computeBatchKey(batchId);
        if (batches[batchKey].anchoredAt != 0) {
            revert BatchAlreadyAnchored(batchId);
        }

        batches[batchKey] = BatchRecord({
            merkleRoot: merkleRoot,
            eventCount: eventCount,
            anchoredAt: uint64(block.timestamp),
            uri: uri
        });

        emit BatchAnchored(batchKey, merkleRoot, eventCount, batchId, uri);
    }
}
