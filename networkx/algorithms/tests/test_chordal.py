import pytest

import networkx as nx


@pytest.mark.parametrize("n", range(1, 6))
def test_chordal_graph_clique_ignores_selfloops(n):
    """The one and only chordal graph clique of a complete graph K_n is the
    set of n nodes. Ensure this is the case even when self-loops are present."""
    G = nx.complete_graph(n)
    assert list(nx.chordal_graph_cliques(G)) == [frozenset(G)]
    G.add_edge(0, 0)
    assert list(nx.chordal_graph_cliques(G)) == [frozenset(G)]


@pytest.mark.parametrize(
    ("G", "expected"),
    (
        # Actual trees (so treewidth == 1)
        (nx.path_graph(5), 1),
        (nx.balanced_tree(2, 3), 1),
        (nx.star_graph(6), 1),
        # Graphs with maximal cliques
        (nx.cycle_graph(3), 2),
        (nx.barbell_graph(4, 6), 3),
        (nx.lollipop_graph(7, 2), 6),
    ),
)
def test_chordal_graph_treewidth(G, expected):
    assert nx.chordal_graph_treewidth(G) == expected


def test_chordal_graph_treewidth_highest_degree_node_not_in_clique():
    """chordal_graph_cliques often yields the largest clique first. In this
    example, the highest degree node (the center of the star) is *not*
    in the largest maximal clique and thus *isn't* yielded first.

    This test case fails if `max(nx.chordal_graph_cliques)` doesn't include
    `key=len`. See gh-8470."""
    G = nx.star_graph(10)
    G.add_edges_from(nx.complete_graph("abcde").edges)
    G.add_edge(5, "a")  # Connect a "spoke" on the star to the K5

    assert nx.chordal_graph_treewidth(G) == 4  # len(K5) - 1


class TestMCS:
    @classmethod
    def setup_class(cls):
        # simple graph
        connected_chordal_G = nx.Graph()
        connected_chordal_G.add_edges_from(
            [
                (1, 2),
                (1, 3),
                (2, 3),
                (2, 4),
                (3, 4),
                (3, 5),
                (3, 6),
                (4, 5),
                (4, 6),
                (5, 6),
            ]
        )
        cls.connected_chordal_G = connected_chordal_G

        chordal_G = nx.Graph()
        chordal_G.add_edges_from(
            [
                (1, 2),
                (1, 3),
                (2, 3),
                (2, 4),
                (3, 4),
                (3, 5),
                (3, 6),
                (4, 5),
                (4, 6),
                (5, 6),
                (7, 8),
            ]
        )
        chordal_G.add_node(9)
        cls.chordal_G = chordal_G

        non_chordal_G = nx.Graph()
        non_chordal_G.add_edges_from([(1, 2), (1, 3), (2, 4), (2, 5), (3, 4), (3, 5)])
        cls.non_chordal_G = non_chordal_G

        self_loop_G = chordal_G.copy()
        self_loop_G.add_edge(1, 1)
        cls.self_loop_G = self_loop_G

    @pytest.mark.parametrize("G", (nx.DiGraph(), nx.MultiGraph(), nx.MultiDiGraph()))
    def test_is_chordal_not_implemented(self, G):
        with pytest.raises(nx.NetworkXNotImplemented):
            nx.is_chordal(G)

    def test_is_chordal(self):
        assert not nx.is_chordal(self.non_chordal_G)
        assert nx.is_chordal(self.chordal_G)
        assert nx.is_chordal(self.connected_chordal_G)
        assert nx.is_chordal(nx.Graph())
        assert nx.is_chordal(nx.complete_graph(3))
        assert nx.is_chordal(nx.cycle_graph(3))
        assert not nx.is_chordal(nx.cycle_graph(5))
        assert nx.is_chordal(self.self_loop_G)

    def test_induced_nodes(self):
        G = nx.generators.classic.path_graph(10)
        Induced_nodes = nx.find_induced_nodes(G, 1, 9, 2)
        assert Induced_nodes == {1, 2, 3, 4, 5, 6, 7, 8, 9}
        pytest.raises(
            nx.NetworkXTreewidthBoundExceeded, nx.find_induced_nodes, G, 1, 9, 1
        )
        Induced_nodes = nx.find_induced_nodes(self.chordal_G, 1, 6)
        assert Induced_nodes == {1, 2, 4, 6}
        pytest.raises(nx.NetworkXError, nx.find_induced_nodes, self.non_chordal_G, 1, 5)

    def test_graph_treewidth(self):
        with pytest.raises(nx.NetworkXError, match="Input graph is not chordal"):
            nx.chordal_graph_treewidth(self.non_chordal_G)
        G = nx.complete_graph(5, create_using=nx.DiGraph)
        with pytest.raises(nx.NetworkXNotImplemented, match=".*directed"):
            nx.chordal_graph_treewidth(G)

    def test_chordal_find_cliques(self):
        cliques = {
            frozenset([9]),
            frozenset([7, 8]),
            frozenset([1, 2, 3]),
            frozenset([2, 3, 4]),
            frozenset([3, 4, 5, 6]),
        }
        assert set(nx.chordal_graph_cliques(self.chordal_G)) == cliques
        assert set(nx.chordal_graph_cliques(self.self_loop_G)) == cliques
        assert set(nx.chordal_graph_cliques(nx.path_graph([1, 1]))) == {frozenset([1])}
        with pytest.raises(nx.NetworkXError, match="Input graph is not chordal"):
            set(nx.chordal_graph_cliques(self.non_chordal_G))
        with pytest.raises(nx.NetworkXError, match="Input graph is not chordal"):
            set(nx.chordal_graph_cliques(nx.cycle_graph(5)))

    def test_chordal_find_cliques_path(self):
        G = nx.path_graph(10)
        cliqueset = nx.chordal_graph_cliques(G)
        for u, v in G.edges():
            assert frozenset([u, v]) in cliqueset or frozenset([v, u]) in cliqueset

    def test_chordal_find_cliquesCC(self):
        cliques = {frozenset([1, 2, 3]), frozenset([2, 3, 4]), frozenset([3, 4, 5, 6])}
        cgc = nx.chordal_graph_cliques
        assert set(cgc(self.connected_chordal_G)) == cliques

    @pytest.mark.parametrize(
        "G",
        (
            nx.barbell_graph(6, 2),
            nx.cycle_graph(15),
            nx.wheel_graph(20),
            nx.grid_graph([10, 4]),
            nx.ladder_graph(15),
            nx.star_graph(5),
            nx.bull_graph(),
            nx.fast_gnp_random_graph(20, 0.3, seed=1),
        ),
    )
    def test_complete_to_chordal_graph(self, G):
        H, a = nx.complete_to_chordal_graph(G)
        assert nx.is_chordal(H)
        assert len(a) == len(H) == len(G)
        if nx.is_chordal(G):
            assert nx.utils.graphs_equal(G, H)
        # Test that the ordering specified by alpha is a perfect elimination
        # ordering of H
        for n in sorted(a, key=a.get):
            H.remove_node(n)
            assert nx.is_chordal(H)

    @pytest.mark.parametrize("n", range(5, 10))
    def test_complete_to_chordal_wheel(self, n):
        """Every cycle involving the 'hub' node is already triangulated, but the
        cycle defined by the 'rim' (without the 'hub') is not. This is an
        `CL = len(G) - 1` cycle, which is triangulated by `CL - 3` edges."""
        G = nx.wheel_graph(n)
        assert not nx.is_chordal(G)
        H, alpha = nx.complete_to_chordal_graph(G)
        chordalizing_edges = set(H.edges) - set(G.edges)
        assert len(chordalizing_edges) == len(G) - 4

    def test_complete_to_chordal_honeycombed_C5(self):
        """Test case derived from figure 6 of the Berry et. al. paper
        (see References section of nx.complete_to_chordal_graph docstring).

        The test case is a graph composed of 3 5-cycles, each cycle sharing one
        edge with each other cycle and all three sharing a central node. The
        graph can be visualized as 3 pentagons in a honeycomb-like arrangement.

        A minimum triangulation of this graph is consistent with the triangulation
        of each of the three 5-cycles, resulting in 6 ([3 C5] * [2 edges per C5] = 6)
        edges being added."""
        G = nx.Graph(
            [
                (0, 1),
                (0, 2),
                (0, 3),
                (1, 5),
                (4, 5),
                (2, 4),
                (2, 9),
                (8, 9),
                (8, 3),
                (3, 7),
                (7, 6),
                (6, 1),
            ]
        )
        assert not nx.is_chordal(G)
        H, alpha = nx.complete_to_chordal_graph(G)
        chordalizing_edges = set(H.edges) - set(G.edges)
        assert len(chordalizing_edges) == 6
        # Test that the ordering specified by alpha is a perfect elimination
        # ordering of H
        for n in sorted(a, key=a.get):
            H.remove_node(n)
            assert nx.is_chordal(H)
