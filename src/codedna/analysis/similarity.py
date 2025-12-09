"""
Similarity analysis and clustering for code fingerprints.

Provides tools to compare fingerprints, find similar code,
and cluster codebases by style/structure.
"""

from dataclasses import dataclass
from typing import Optional
import numpy as np

from codedna.analysis.fingerprint import CodeFingerprint


@dataclass
class SimilarityResult:
    """Result of comparing two fingerprints."""

    fingerprint_a: CodeFingerprint
    fingerprint_b: CodeFingerprint
    cosine_similarity: float
    euclidean_distance: float
    feature_differences: dict[str, float]

    @property
    def similarity_score(self) -> float:
        """Overall similarity score (0-1, higher = more similar)."""
        return self.cosine_similarity

    @property
    def is_similar(self, threshold: float = 0.8) -> bool:
        """Whether the fingerprints are considered similar."""
        return self.cosine_similarity >= threshold

    def top_differences(self, n: int = 5) -> list[tuple[str, float]]:
        """Get the top n features with largest differences."""
        sorted_diffs = sorted(
            self.feature_differences.items(),
            key=lambda x: abs(x[1]),
            reverse=True,
        )
        return sorted_diffs[:n]


def compare_fingerprints(
    fp_a: CodeFingerprint,
    fp_b: CodeFingerprint,
) -> SimilarityResult:
    """
    Compare two fingerprints and compute similarity metrics.

    Args:
        fp_a: First fingerprint
        fp_b: Second fingerprint

    Returns:
        SimilarityResult with comparison metrics
    """
    vec_a = fp_a.vector
    vec_b = fp_b.vector

    # Ensure vectors are same length (pad shorter with zeros if needed)
    max_len = max(len(vec_a), len(vec_b))
    if len(vec_a) < max_len:
        vec_a = np.pad(vec_a, (0, max_len - len(vec_a)))
    if len(vec_b) < max_len:
        vec_b = np.pad(vec_b, (0, max_len - len(vec_b)))

    # Cosine similarity
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a > 0 and norm_b > 0:
        cosine_sim = np.dot(vec_a, vec_b) / (norm_a * norm_b)
    else:
        cosine_sim = 0.0

    # Euclidean distance
    euclidean_dist = np.linalg.norm(vec_a - vec_b)

    # Feature-wise differences
    labels_a = fp_a.feature_labels
    labels_b = fp_b.feature_labels
    all_labels = labels_a if len(labels_a) >= len(labels_b) else labels_b

    feature_diffs = {}
    for i, label in enumerate(all_labels):
        if i < len(vec_a) and i < len(vec_b):
            # Normalize difference by max value to get relative difference
            max_val = max(abs(vec_a[i]), abs(vec_b[i]), 1.0)
            feature_diffs[label] = (vec_a[i] - vec_b[i]) / max_val

    return SimilarityResult(
        fingerprint_a=fp_a,
        fingerprint_b=fp_b,
        cosine_similarity=float(cosine_sim),
        euclidean_distance=float(euclidean_dist),
        feature_differences=feature_diffs,
    )


def find_similar(
    target: CodeFingerprint,
    candidates: list[CodeFingerprint],
    top_n: int = 5,
    threshold: float = 0.0,
) -> list[tuple[CodeFingerprint, float]]:
    """
    Find fingerprints most similar to the target.

    Args:
        target: The fingerprint to compare against
        candidates: List of candidate fingerprints
        top_n: Number of results to return
        threshold: Minimum similarity threshold (0-1)

    Returns:
        List of (fingerprint, similarity_score) tuples, sorted by similarity
    """
    results = []

    for candidate in candidates:
        comparison = compare_fingerprints(target, candidate)
        if comparison.cosine_similarity >= threshold:
            results.append((candidate, comparison.cosine_similarity))

    # Sort by similarity (descending)
    results.sort(key=lambda x: x[1], reverse=True)

    return results[:top_n]


@dataclass
class Cluster:
    """A cluster of similar fingerprints."""

    id: int
    fingerprints: list[CodeFingerprint]
    centroid: np.ndarray

    @property
    def size(self) -> int:
        return len(self.fingerprints)

    @property
    def file_paths(self) -> list[str]:
        return [fp.file_path or "<unknown>" for fp in self.fingerprints]


def cluster_fingerprints(
    fingerprints: list[CodeFingerprint],
    n_clusters: Optional[int] = None,
    method: str = "kmeans",
) -> list[Cluster]:
    """
    Cluster fingerprints by similarity.

    Args:
        fingerprints: List of fingerprints to cluster
        n_clusters: Number of clusters (auto-detected if None)
        method: Clustering method ("kmeans" or "hierarchical")

    Returns:
        List of Cluster objects
    """
    if len(fingerprints) < 2:
        if fingerprints:
            return [Cluster(0, fingerprints, fingerprints[0].vector)]
        return []

    # Build feature matrix
    vectors = np.array([fp.vector for fp in fingerprints])

    # Normalize vectors
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1  # Avoid division by zero
    normalized = vectors / norms

    # Auto-detect number of clusters if not specified
    if n_clusters is None:
        n_clusters = min(max(2, len(fingerprints) // 5), 10)

    n_clusters = min(n_clusters, len(fingerprints))

    if method == "kmeans":
        clusters = _kmeans_cluster(normalized, n_clusters)
    else:
        clusters = _hierarchical_cluster(normalized, n_clusters)

    # Build Cluster objects
    result = []
    for cluster_id, indices in enumerate(clusters):
        cluster_fps = [fingerprints[i] for i in indices]
        cluster_vectors = normalized[indices]
        centroid = np.mean(cluster_vectors, axis=0)
        result.append(Cluster(cluster_id, cluster_fps, centroid))

    return result


def _kmeans_cluster(
    vectors: np.ndarray,
    n_clusters: int,
    max_iterations: int = 100,
) -> list[list[int]]:
    """Simple K-means clustering implementation."""
    n_samples = len(vectors)

    # Initialize centroids randomly
    rng = np.random.default_rng(42)
    centroid_indices = rng.choice(n_samples, n_clusters, replace=False)
    centroids = vectors[centroid_indices].copy()

    labels = np.zeros(n_samples, dtype=int)

    for _ in range(max_iterations):
        # Assign points to nearest centroid
        distances = np.array([
            [np.linalg.norm(vec - centroid) for centroid in centroids]
            for vec in vectors
        ])
        new_labels = np.argmin(distances, axis=1)

        # Check for convergence
        if np.array_equal(labels, new_labels):
            break
        labels = new_labels

        # Update centroids
        for i in range(n_clusters):
            mask = labels == i
            if np.any(mask):
                centroids[i] = np.mean(vectors[mask], axis=0)

    # Group indices by cluster
    clusters = [[] for _ in range(n_clusters)]
    for idx, label in enumerate(labels):
        clusters[label].append(idx)

    # Remove empty clusters
    clusters = [c for c in clusters if c]

    return clusters


def _hierarchical_cluster(
    vectors: np.ndarray,
    n_clusters: int,
) -> list[list[int]]:
    """Simple hierarchical clustering (agglomerative)."""
    n_samples = len(vectors)

    # Start with each point in its own cluster
    clusters = [[i] for i in range(n_samples)]

    # Compute initial distance matrix
    def cluster_distance(c1: list[int], c2: list[int]) -> float:
        """Average linkage distance between clusters."""
        total = 0.0
        count = 0
        for i in c1:
            for j in c2:
                total += np.linalg.norm(vectors[i] - vectors[j])
                count += 1
        return total / count if count > 0 else float("inf")

    # Merge until we reach desired number of clusters
    while len(clusters) > n_clusters:
        # Find two closest clusters
        min_dist = float("inf")
        merge_i, merge_j = 0, 1

        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                dist = cluster_distance(clusters[i], clusters[j])
                if dist < min_dist:
                    min_dist = dist
                    merge_i, merge_j = i, j

        # Merge the two closest clusters
        clusters[merge_i] = clusters[merge_i] + clusters[merge_j]
        clusters.pop(merge_j)

    return clusters


def compute_distance_matrix(fingerprints: list[CodeFingerprint]) -> np.ndarray:
    """
    Compute pairwise distance matrix for a list of fingerprints.

    Args:
        fingerprints: List of fingerprints

    Returns:
        NxN numpy array of pairwise distances
    """
    n = len(fingerprints)
    matrix = np.zeros((n, n))

    for i in range(n):
        for j in range(i + 1, n):
            comparison = compare_fingerprints(fingerprints[i], fingerprints[j])
            # Use 1 - similarity as distance
            distance = 1 - comparison.cosine_similarity
            matrix[i, j] = distance
            matrix[j, i] = distance

    return matrix


def find_anomalies(
    fingerprints: list[CodeFingerprint],
    threshold: float = 2.0,
) -> list[tuple[CodeFingerprint, float]]:
    """
    Find fingerprints that are statistical outliers.

    Uses z-score to identify fingerprints whose features deviate
    significantly from the mean.

    Args:
        fingerprints: List of fingerprints to analyze
        threshold: Z-score threshold for anomaly detection

    Returns:
        List of (fingerprint, anomaly_score) for detected anomalies
    """
    if len(fingerprints) < 3:
        return []

    # Build feature matrix
    vectors = np.array([fp.vector for fp in fingerprints])

    # Compute mean and std for each feature
    means = np.mean(vectors, axis=0)
    stds = np.std(vectors, axis=0)
    stds[stds == 0] = 1  # Avoid division by zero

    # Compute z-scores
    z_scores = np.abs((vectors - means) / stds)

    # Compute anomaly score (max z-score across features)
    anomaly_scores = np.max(z_scores, axis=1)

    # Find anomalies
    anomalies = []
    for i, score in enumerate(anomaly_scores):
        if score > threshold:
            anomalies.append((fingerprints[i], float(score)))

    # Sort by anomaly score (descending)
    anomalies.sort(key=lambda x: x[1], reverse=True)

    return anomalies
