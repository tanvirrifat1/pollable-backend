/* Disable DataTables responsive column collapsing on Ads changelist */
(function () {
  function disableResponsive() {
    if (typeof window.$ === 'undefined' || !window.$.fn || !window.$.fn.DataTable) return;
    var table = window.$('#result_list');
    if (!table.length) return;
    if (window.$.fn.DataTable.isDataTable('#result_list')) {
      var dt = table.DataTable();
      if (dt.responsive) {
        dt.destroy();
        /* Re-init without responsive so all columns stay visible */
        table.DataTable({ responsive: false, paging: false, info: false, searching: false, ordering: false });
      }
    }
  }
  document.addEventListener('DOMContentLoaded', disableResponsive);
  /* Also try after a short delay in case Jazzmin inits DataTables late */
  document.addEventListener('DOMContentLoaded', function () {
    setTimeout(disableResponsive, 500);
  });
})();
