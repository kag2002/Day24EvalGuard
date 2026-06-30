class AnnoyIndex:
    def __init__(self, f, metric):
        self.f = f
        self.metric = metric
        self.vectors = []
        self.ids = []
        self.vectors_np = None

    def add_item(self, i, vector):
        self.vectors.append(vector)
        self.ids.append(i)

    def build(self, n_trees):
        import numpy as np
        if self.vectors:
            self.vectors_np = np.array(self.vectors)
        else:
            self.vectors_np = np.empty((0, self.f))

    def get_nns_by_vector(self, vector, n, search_k=-1, include_distances=False):
        import numpy as np
        if self.vectors_np is None or self.vectors_np.shape[0] == 0:
            return ([], []) if include_distances else []
        
        query = np.array(vector)
        q_norm = np.linalg.norm(query)
        if q_norm == 0:
            q_norm = 1.0
        
        norms = np.linalg.norm(self.vectors_np, axis=1)
        norms[norms == 0] = 1.0
        
        # calculate cosine similarity
        cos_sim = np.dot(self.vectors_np, query) / (norms * q_norm)
        # clip values to avoid domain errors
        cos_sim = np.clip(cos_sim, -1.0, 1.0)
        
        # Sort indices descending by cosine similarity
        indices = np.argsort(cos_sim)[::-1][:n]
        results_ids = [self.ids[idx] for idx in indices]
        
        if include_distances:
            # Annoy angular distance is sqrt(2 - 2 * cos_sim)
            distances = [float(np.sqrt(max(0.0, 2.0 - 2.0 * cos_sim[idx]))) for idx in indices]
            return results_ids, distances
        return results_ids

    def save(self, filename, pref=False):
        pass

    def load(self, filename, pref=False):
        pass

    def unload(self):
        pass
