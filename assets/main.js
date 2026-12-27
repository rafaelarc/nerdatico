// Google Programmable Search (custom search box in header)
function executeQuery(viewport) {
  var input = document.getElementById(
    viewport === "lg" ? "cse-search-input-box-id" : "cse-search-input-box-id2"
  );
  if (!input) {
    return false;
  }

  function runSearch() {
    if (
      !window.google ||
      !google.search ||
      !google.search.cse ||
      !google.search.cse.element
    ) {
      return false;
    }
    var element = google.search.cse.element.getElement("searchresults-only0");
    if (!element) {
      return false;
    }
    if (input.value === "") {
      element.clearAllResults();
    } else {
      element.execute(input.value);
    }
    return true;
  }

  if (runSearch()) {
    return false;
  }

  var attempts = 0;
  var timer = setInterval(function () {
    if (runSearch() || ++attempts > 50) {
      clearInterval(timer);
    }
  }, 100);

  return false;
}

// Social media share
function socialMediaPopUp(url, title, width, height) {
  var left = screen.width / 2 - width / 2;
  var top = screen.height / 2 - height / 2;
  window.open(
    url,
    title,
    "toolbar=no, location=no, directories=no, status=no, menubar=no, scrollbars=yes, resizable=no, copyhistory=no, width=" +
      width +
      ", height=" +
      height +
      ", top=" +
      top +
      ", left=" +
      left
  );
}