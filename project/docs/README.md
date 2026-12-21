# Documentation

The site is built with Quarto, and the API reference with quartodoc:

    pixi run docs        # generate the API reference and render the site into docs/_build
    pixi run notebooks   # re-run the notebooks in docs/pages, updating their outputs

The API reference pages (`api/`), `objects.txt` and the cross-reference
inventories (`_inv/`) are generated and not committed. Notebooks are not
executed when the site is rendered: the site shows the outputs saved in them,
so run `pixi run notebooks` after changing the code they use.

To preview while editing, run `pixi run docs` once, then:

    cd docs && pixi run quarto preview

On every push to `main`, the "Render and Publish" workflow builds the site and
deploys it to GitHub Pages from a workflow artifact (no `gh-pages` branch;
the repository's Pages source must be "GitHub Actions").
