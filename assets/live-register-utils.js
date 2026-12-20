(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.ApophisLiveRegisterUtils = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  function filterApiResults(results, status, category) {
    return results.filter(function (item) {
      return (status === 'all' || item.status === status) &&
        (category === 'all' || item.cat === category);
    });
  }

  function summarizeStatuses(results) {
    return results.reduce(function (counts, item) {
      counts[item.status] = (counts[item.status] || 0) + 1;
      return counts;
    }, {});
  }

  function listCategories(results) {
    return Array.from(new Set(results.map(function (item) { return item.cat; }))).sort();
  }

  return { filterApiResults, summarizeStatuses, listCategories };
});
