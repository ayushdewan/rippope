#!/usr/bin/env python3
"""Gets the problems of Google Code Jam and Kick Start from the pages of the archive.

usage: tools/fetch_codejam.py --pages DIR            write tools/packs/codejam/problems.json from the pages in DIR
       tools/fetch_codejam.py --pages DIR --fetch    first download the pages that are missing there
       tools/fetch_codejam.py --pages DIR --check    also list what looks wrong in the texts

The archive is https://zibada.guru/gcj/. Every round has one page with all its problems, kept in DIR as <round>.html. They
are asked for one at a time, a second apart, and only if robots.txt allows it.

The statements come in three styles: HTML with bold variables and <sub>, monospaced text with entities, and TeX between
$$$. All of them become the plain notation that app/rippope/mathtext.blood sets, by the rules of tools/fetch_statements.py.

problems.json holds {id: problem}, an id being <round>-<letter>, and each problem has:
  round, contest, year, letter, title
  story          paragraphs: the problem, then the explanations of the samples
  input, output  paragraphs in one text, with an empty line between them
  limits         [[rule, the test set it is for]]
  time_ms, mem_mb  the largest of all test sets, or null
  samples        [[input, output]], exactly as on the page
  sets           [{name, points, solved, tried, rate}]: `tried` is the number of people in the round, which follows from the
                 solve rates of all its problems. The pages give no points
  pictures       how many were left out
  interactive    whether the program talks to a judge. `input` then has the text about both sides and `output` is empty
A paragraph with a line break or two spaces in a row is preformatted: grids, tables and code, to be set in a monospaced face.
An empty line within such a block is a single space, so that "\\n\\n" always stands between paragraphs.
"""
import html
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from fetch_statements import DOWN, UP, plain_math, script  # noqa: E402

OUT = ROOT / "tools" / "packs" / "codejam" / "problems.json"
SITE = "https://zibada.guru"
INDEX = f"{SITE}/gcj/"
AGENT = "python"

# Marks within a line of text: monospaced text, and letters whose look has a meaning.
CODE, PLAIN, LIT, UNLIT = "\ue000", "\ue001", "\ue002", "\ue003"
# Before a paragraph that is a heading, and behind one with a picture after it.
HEAD, SEEN = "\ue004", "\ue005"

# Sections that only tell how the contest went, by their heading, and the same without a heading of their own.
SKIPPED = r"(local )?testing tool|welcome to the practice session!|important note"
CONTEST = (
    r"The following additional sample fits the limits of |Usually, Google Code Jam problems have 1 Small|"
    r"This problem has (only 1|2) Small (input|dataset)s? and no Large|"
    r"Note that, unusually for a Code Jam problem|1\n16 50$|So, you can consider doing some computation|"
    r"Note: there are additional samples that are not run on|Note: Sample 2 is not valid for Test set 1"
)
# Sentences within a paragraph that point to pages of the contest.
SAID = re.compile(
    r" *See the (Competing section of the )?FAQ for an explanation of what that means, and what formats of [\w-]+ numbers we accept\.( You can also read there about the format of our input real numbers, [^.]*'\.' character\.)?|"
    r""" *\(See "What if a test case has multiple correct solutions\?" in the Competing section of the FAQ\.\)?|"""
    r" *This information about multiple solutions will not be explicitly stated in the remainder of the \d+ contest\.\)?|"
    r" *See the FAQ for an explanation of what it means to flush the buffer\.|"
    r" *To help you debug, a local testing tool script \(in Python\) is provided at the very end of the problem statement\.|"
    r" *The local testing tool also uses smaller cases\.|"
    r" *Remember that once you submit a Small and it is accepted.*?later rounds\."
)
# What this sentence is about has to be in the text itself.
ASKED = "You should make sure you have read the information in the Interactive Problems section of our FAQ."
# Headings that say nothing: the text under them speaks for itself.
SILENT = r"problem|the story|introduction|notes?|(sample )?explanation.*|new lottery game|family hotel|genetic sequences|gnumbers|soldiers|sample.*"

# Where bold or underlined letters mean something, they get brackets: the tag, and the words that speak of them.
LOOKS = {
    "2014qr-D": ("b", "in bold", "in brackets"),
    "2016r3-D": ("u", "The underline on", "The brackets around"),
    "2018r2-C": ("b", "bold indicates", "brackets indicate"),
    "2020iow-A": ("u", "underlined the critical difference between the two parts", "put the critical difference between the two parts in brackets"),
    "2020iow-C": ("u", "underlined the critical difference between the two parts", "put the critical difference between the two parts in brackets"),
    "2020qr-E": ("u", "underlined", "in brackets"),
    "2022r1b-A": ("tex", "The underlined pancakes", "The pancakes in brackets"),
    "ks2018a-C": ("u", "highlighted", "shown in brackets"),
    "ks2018d-A": ("", "bold and underlined numbers are the odd numbers", "odd numbers are the ones that matter"),
    "ks2020a-C": ("b", "in bold", "in brackets"),
    "ks2020c-A": ("b", "highlighted below", "shown in brackets below"),
    "ks2020d-A": ("u", "bold and underlined numbers", "numbers in brackets"),
    "ks2022c-D": ("u", "underlined", "in brackets"),
}

# Slips of the pages themselves, and what they leave open: old and new text of the page, any
# blank being any space. What is added was checked with the
# samples, the analysis or the official answers.
FIXES = {
    "2016r3-A": [("f you request a", "If you request a")],
    "2017r3-D": [(", for all i. 1 &le;", ", for all i.<br/> 1 &le;")],
    "2018wf-C": [("<p> For each test case, the multiset", "<h3>Note</h3><p> For each test case, the multiset"), ("<b>(See important warning in the input/output section).</b>", "")],
    "2020r2-D": [("length of <b>P</b> = <b>K</b> <b>P</b>", "length of <b>P</b> = <b>K</b><br/> <b>P</b>")],
    "2022r1c-B": [('<div style="display: none">1</div>', "")],
    "2022wf-B": [(r"{\Delta_{x}}^2 + {\Delta_{y}}^2 \le {\Delta_{t}}^2", r"Δx^2 + Δy^2 \le Δt^2"), (r"\Delta_{x}", "Δx"), (r"\Delta_{y}", "Δy"), (r"\Delta_{t}", "Δt")],
    "ks2013b-E": [("on a single cell within the overall playing board.", "on a single cell within the overall playing board. The cell in row r and column c touches the cells (r, c - 1), (r, c + 1), (r - 1, c), (r - 1, c + 1), (r + 1, c - 1) and (r + 1, c), if they are on the board.")],
    "ks2014d-C": [("(The segment for second case in sample can be seen as below) MIA-ORD, DFW-JFK, SFO-DFW, JFK-MIA", "")],
    "ks2015d-B": [("needed to collect all of the balloons, returns", "needed to collect all of the balloons, rounded up to a whole number, or")],
    "ks2016c-D": [("The first line of each case", "The first line of the input gives the number of test cases, <b>T</b>. <b>T</b> test cases follow. The first line of each case")],
    "ks2017g-B": [("First line of the each test case will contain an integer <b>N</b>.", "")],
    "ks2018d-B": [("$ne;", "&ne;")],
    "ks2018g-C": [("<b>V<sub>S<sub>R</sub>S<sub>C</sub></sub></b>", "<b>V</b>[S<sub>R</sub>, S<sub>C</sub>]"), ("<b>V<sub>T<sub>R</sub>T<sub>C</sub></sub></b>", "<b>V</b>[T<sub>R</sub>, T<sub>C</sub>]")],
    "ks2019c-A": [("<code>N</code>, <code>S</code>, <code>E</code>", "'N', 'S', 'E'")],
    "ks2019e-A": [("n the second sample case", "In the second sample case")],
    "ks2019e-B": [("For at least TODO% of the test cases", "For some of the test cases")],
    "ks2020d-B": [("4th note with pitch 4 is lower than our 5th note with pitch 5", "4th note with pitch 5 is lower than our 5th note with pitch 6")],
    "ks2022e-D": [("(`X_k", "(\\mathbf{X_k}")],
    "ks2022f-B": [("|level_a - level_b | = 1", "|level[a] - level[b]| = 1")],
}

# Pictures with facts that the text needs: which picture of the page, counted from 0, and what stands there instead.
DRAWN = {
    "2014r1c-C": {0: "<pre>.SS..\nSxxS.\n.SS..\n.....</pre>"},
    "2015qr-C": {0: "<pre>    1   i   j   k\n1   1   i   j   k\ni   i  -1   k  -j\nj   j  -k  -1   i\nk   k   j  -i  -1</pre>"},
    "2015r2-D": {0: "<pre>3 3 3 3 3\n3 3 3 3 3\n2 2 2 2 2</pre>", 1: "<pre>2 2 2 2 2\n3 3 3 3 3\n3 3 3 3 3</pre>"},
    "2018r1c-A": {0: "<pre>C1 A2 K3 E4\nT1 O2 R3 N4\nS1 H2 O3 W4</pre>", 1: "<pre>C1 O2 R3 N4\nS1 A2 K3 E4\nC1 H2 R3 E4</pre>"},
    "2020r1a-B": {0: "<pre>1\n1 1\n1 2 1\n1 3 3 1\n1 4 6 4 1</pre>"},
    "2021r1b-C": {0: "<p>Two towers, from the top down: 1, 2, 3 and 4, 5.</p>", 1: "<p>Two towers, from the top down: 1, 2, 3 and 6, 4, 5.</p>", 2: "<p>Three towers, from the top down: 1, 2, 3 and 4, 5 and 6.</p>", 3: "<p>Three towers, from the top down: 1, 2, 3 and 3, 4, 5 and 0, 9, 6.</p>"},
    # The matrices follow from the totals of the samples and from what the text says about their squares.
    "2021r3-B": {
        0: "<pre>. . . .   3\n. . . .   2\n. . . .   3\n. . . .   3\n\n3 3 2 3</pre>",
        1: "<pre>//\\/   \\///   //\\/\n//\\\\   /\\\\/   \\/\\/\n\\///   ///\\   ///\\\n/\\//   //\\/   /\\//</pre>", 2: "", 3: "",
        4: "<pre>/\\\\   \\/\\   \\\\/\n\\//   /\\/   //\\</pre>", 5: "", 6: "",
        7: "<pre>/\\/\n\\\\\\\n/\\/</pre>",
    },
    "2022r2-A": {0: "<pre>1  2  3        1  2  3  4  5\n8  9  4       16 17 18 19  6\n7  6  5       15 24 25 20  7\n              14 23 22 21  8\n              13 12 11 10  9</pre>"},
    "ks2014a-B": {
        0: "",
        1: "<p>A is the segment at the top, B the upper right one, C the lower right one, D the one at the bottom, E the lower left one, F the upper left one and G the one in the middle. In the order A to G, with 1 for a segment that is lit, the numerals are:</p><pre>0 1111110\n1 0110000\n2 1101101\n3 1111001\n4 0110011\n5 1011011\n6 1011111\n7 1110000\n8 1111111\n9 1111011</pre>",
        2: "<pre>1011011 1011111 1010000 1011111 1011011</pre>",
        3: "<pre>0010011</pre>",
    },
    "ks2016a-C": {0: "<p>10000 &times; (1 + r)<sup>3</sup> = 3000 &times; (1 + r)<sup>2</sup> + 4000 &times; (1 + r) + 5000</p>"},
    "ks2020f-C": {0: "<p>Row r has 2r - 1 rooms, from left to right (r, 1) to (r, 2r - 1). Room (r, p) is connected to (r, p - 1) and (r, p + 1), and also to (r + 1, p + 1) if p is odd or to (r - 1, p - 1) if p is even, where these rooms exist.</p>"},
}

# Sentences about the pictures that are left out: old and new words of the finished text. `*` is the rest of the paragraph.
WORDS = {
    "2008r3-A": [("In the following picture the interior*", ""), ("The gray area below indicates*", ""), ("Consider again the first picture*", "")],
    "2008r3-B": [("Consider the following grid:", ""), ("Gray cells represent walls*", ""), ("the first wall it hits, resulting in:", "the first wall it hits."), ("you go through the yellow portal to the blue portal:", "you go through the yellow portal to the blue portal: you come out in the empty cell in front of it, and going through counts as one move.")],
    "2008r3-C": [("As in this picture*", "")],
    "2008wf-B": [("the picture below illustrates a room", "take a room")],
    "2008wf-C": [("Below is a typical 3 by 4 grid*", "")],
    "2008wf-D": [("Consider this example. A green tile*", "Consider the second sample case, where 'T' is a forest, '#' is an empty island and '.' is water."), ("One optimal solution starts out by building the following*", "One optimal solution starts out by building bridges from the base camp forest to (1, 2), (1, 3), (2, 1), (2, 2), (3, 2) and (3, 3), given as (row, column).")],
    "2008wf-E": [("The picture below depicts*", ""), ("The following picture shows a solution for the example above. By", "In the second sample, by"), ("Note that the second sample is our example in the pictures above.", "")],
    "2009r1a-B": [("The second case is depicted in the diagram below. The pedestrian", "In the second case, the pedestrian")],
    "2009r2-B": [(", just like the picture", ""), (' Cell "A" becomes empty.', ""), (' Cell "B" becomes empty.', "")],
    "2009r3-A": [("For example, in this picture:", ""), ("Box 1 can be pushed*", ""), ("The situation is stable, since all 4*", ""), ("Now, we are in dangerous mode*", ""), ("Making the boxes stable again.", "")],
    "2009wf-A": [("In the picture below there are*", "")],
    "2010r1a-A": [("The left configuration is legal, but the right one is not.", "The first configuration is legal, but the second one is not.")],
    "2010r1c-A": [("On the above picture*", "")],
    "2010r1c-C": [("Here is an example showing the bark*", ""), ("The first example test case represents the image above.", "")],
    "2010r2-B": [("A sample tournament schedule along with the ticket prices is given in the figure above. Suppose that the constraints are", "In the second sample case, the constraints are"), ("1, 3}, the optimal", "1, 3}, and the optimal")],
    "2010r2-D": [("Example:", ""), ("In the picture below, there are*", "")],
    "2010wf-E": [("Example:", ""), ("In the example above, there are", "For example, take these")],
    "2010wf-F": [("For example, in the picture below*", "")],
    "2011r1b-C": [("In the following example, three*", ""), ("In the image above, starting*", "")],
    "2011r3-C": [("Here are two ways of assigning*", ""), ("In both cases, we avoid*", "")],
    "2012qr-D": [
        ("The following diagrams explain the cases:", "These are the cases."),
        ("In the following cases, light approaches a corner and is reflected, changing its direction:", "Light that approaches a corner can be reflected, changing its direction."),
        ("In the first two cases, light approached*", "If it approaches two adjacent mirrors at the point where they meet, it is reflected in the same way as if it had hit the middle of a long mirror. If it approaches the corners of three adjacent mirrors, it returns in exactly the direction it came from."),
        ("In the following cases, light approaches the corners*", "Light can also approach the corners of one or more mirrors without bouncing, and continue in the same direction."),
        ("In the final case, light approaches*", "Light that approaches the corner of one mirror can also be destroyed."),
        ("The mirror was in the path*", "This happens when the mirror is in the path of the light and the ray of light doesn't approach the corners of any other mirrors."),
    ],
    "2012r1b-B": [("These constraints are illustrated below:", ""), ("• In the first image*", ""), ("• In the second image*", ""), ("• In the third image*", ""), ("• In the fourth image*", "")],
    "2012r1c-A": [("The following example class diagram illustrates the property of diamond inheritance.", "Here is an example of diamond inheritance."), (" An arrow pointing from X to Y indicates that class X inherits from class Y.", ""), ("In this class diagram, D", "D")],
    "2012r2-A": [(" (see figures below)", ""), ("The picture below depicts the starting*", ""), ("The picture below depicts the situation after*", "")],
    "2012r2-C": [("In this example, the fourth", "In the fourth sample case, the fourth")],
    "2012r3-B": [("Here is an example board with S = 5:", "")],
    "2012wf-D": [("The image illustrates the first*", "")],
    "2013r1b-B": [("Consider the example in the picture. The first", "For example, the first")],
    "2013r2-D": [("The picture depicts the gameplay in the first sample case. The ball", "In the first sample case, the ball")],
    "2013wf-A": [(", going as in the picture in the statement", "")],
    "2014r1c-B": [('The previous figure is one way Yahya could connect the cars "ab", "bc" and "cd" to make a valid train:', 'For example, Yahya could connect the cars "ab", "bc" and "cd" to make a valid train:')],
    "2014r1c-C": [('Enclosed points are marked with an "x".', 'The stones are marked with an "S", and the other enclosed points with an "x":')],
    "2014wf-C": [("The first case can be drawn as follows:", "The first case can be drawn with a line of symmetry."), ("One way of drawing the third case with a symmetry line is as follows:", "The third case can be drawn with a line of symmetry, too.")],
    "2015iow-C": [("In Case #3, these are the possible paths:", "")],
    "2015qr-D": [("these are the five possible 4-ominoes:", "there are 5 possible 4-ominoes and 108 possible 7-ominoes."), ("And here are some of the 108*", "")],
    "2015r1b-B": [(" One is illustrated below.", ""), ("Here are illustrations of sample*", "")],
    "2015r2-D": [("(Imagine that the unseen*", ""), ("(Again, imagine that*", ""), ("the two depicted in the problem statement", "the two shown in the problem statement")],
    "2015r3-A": [("Here is the org chart for Case #2:", ""), ("The optimal strategy is to save employees", "In Case #2, the optimal strategy is to save employees")],
    "2016iow-B": [("For example, this diagram shows*", ""), ("For Cases #1 and #2, refer to the illustration above. ", "")],
    "2016qr-D": [("Here's an illustration of how*", "")],
    "2016r1c-B": [("The four ways to get", "In Case #1, the four ways to get")],
    "2016wf-C": [("The pictures below illustrate the first two*", "")],
    "2016wf-E": [("Here is a diagram of the optimal path*", "")],
    "2017r1c-A": [(", as illustrated by this example:", ".")],
    "2018qr-C": [(" in the left figure below", ""), ("See below for another example.*", "")],
    "2018qr-D": [("The following rough image*", "")],
    "2018r1c-A": [("Each of the example is illustrated in the following image:", "This is how the examples are made:"), ("in the image above are independent", "are independent")],
    "2018r2-A": [("Here are the paths that the balls would take*", "")],
    "2019qr-B": [("In the following picture, Lydia's path*", ""), ("Sample Case #2 corresponds to the picture above. Notice", "In Sample Case #2, notice")],
    "2019r1a-A": [("Notice that it is fine for our final cell to share a row, column, or diagonal with our starting cell.", "Notice that it is fine for our final cell to share a row, column, or diagonal with our starting cell. The cells are visited in this order:")],
    "2019r3-D": [("using any of the 4 dashed lines:", "in 4 ways."), ("can be drawn as follows:", "can be drawn.")],
    "2020r1a-B": [("The following image depicts our*", "")],
    "2020r2-B": [("In Sample Case #1, the following picture*", ""), (", as illustrated by the picture below", "")],
    "2020r3-D": [
        ("The following picture illustrates the regions of distinguishable points (in red) and non-distinguishable points (in blue):", "Around these two centers, the distinguishable points form three red squares (left, middle and right), and the non-distinguishable points form two blue sections between them."),
        ("described and depicted in", "described in"),
        ("The following picture illustrates Sample Case #2. There", "In Sample Case #2, there"),
        ("The following picture illustrates Sample Case #3. Notice that the border between the two blue squares consists", "In Sample Case #3, notice that the border between the two squares of non-distinguishable points consists"),
    ],
    "2021r1a-A": [(" (as seen in the image below)", ""), (", as the following image shows", ""), ("As the image shows, the list", "The list")],
    "2021r1a-B": [("For example, in the image above*", "")],
    "2021r1b-A": [
        ("the clock depicted below is showing that the time is exactly 6 hours and 30 minutes after midnight. The hours hand (short black) is", "when a clock shows exactly 6 hours and 30 minutes after midnight, the hours hand is"),
        ("the minutes hand (long black)", "the minutes hand"), ("the seconds hand (red)", "the seconds hand"),
        (" The clock in the picture above, with its hands broken, would look like this.", ""), (" To continue with our example, the fully broken clock could look like this.", ""),
        (" (as in the first picture below)", ","), (" (as in the second picture below)", ""), ("Sample Case #2 is the one pictured in the main part of the statement. The", "In Sample Case #2, the"),
        (", as the pictures in the main part of the statement show", ""), (" (pictured below)", ""), ("In Sample Case #3, the input represents*", ""), (", as shown below", ""),
    ],
    "2021r1b-B": [("The picture below shows a single unit of metal 4 being converted", "For example, a single unit of metal 4 can be converted"), (" as is demonstrated in the picture in the main part of the statement", ", as the example in the statement shows")],
    "2021r1c-B": [("Three calendars from roaring years*", "")],
    "2021r2-B": [("the following pictures illustrates two matrygons. The first one contains", "one matrygon contains"), ("The second one contains", "Another one contains"), ("Each of these matrygons", "Each of the two"), ("pictured in the", "of the")],
    "2021r2-C": [("The picture below illustrates the state*", ""), (" The pictures below illustrate both options.", "")],
    "2021r2-D": [("The picture below illustrates*", "")],
    "2021r3-B": [("shown in the picture below. Note that it produces a single rectangle, shown in blue in the picture. But, since that", "shown below. Note that it produces a single rectangle. But, since that")],
    "2021r3-C": [("The following pictures show the poles*", "")],
    "2021wf-B": [
        ("The following picture illustrates a possible succession of states and operations. The layout has 3 buildings and 3 slides.*", "Here is a possible succession of states and operations. The layout is the one of Sample Case #1, with 3 buildings and 3 slides."),
        ("In the picture above, we can see that after", "After"), ("is the one depicted in", "is the one from"),
        ("The following picture shows the building and*", ""), ("The sets of enabled", "In Sample Case #2, the sets of enabled"),
    ],
    "2021wf-E": [
        ("the following picture illustrates a finite tree defined by the lists L = [3, 0, 0] and R = [2, 0, 2]. Color 2 is blue and color 3 is yellow.", "the lists L = [3, 0, 0] and R = [2, 0, 2] define a finite tree."),
        ("For example, the following picture adds indices to each node in the tree we presented before. Notice", "Notice"),
        ("the following picture shows the first 33 nodes of an infinite tree defined by the lists L = [3, 4, 2, 4] and R = [2, 2, 4, 0]. Color 4 is green.", "the lists L = [3, 4, 2, 4] and R = [2, 2, 4, 0] define an infinite tree."),
        ("the first tree shown in", "the first tree of"), ("the last tree shown in", "the last tree of"),
    ],
    "2022iow-A": [("in the left picture above, N = 2.", "take Sample Case #1 with N = 2."), ("By touching the two highlighted screens we can change the state to that shown in the right picture, which shows 4 letter I's in the top 2 columns and in the bottom 2 columns, and also maintains", "By touching two screens we can change the state to one with 4 letter I's in the top 2 rows and in the bottom 2 rows, which also maintains")],
    "2022iow-C": [(" (as seen below), an optimal route (marked with a red line in the picture above)", ", an optimal route"), (" (as seen above)", ""), (" (also marked in red in the picture)", "")],
    "2022iow-D": [("For example, suppose the left picture*", ""), (" as in the example", "")],
    "2022qr-B": [("Sample Case #1 is the image provided above. The proposed", "In Sample Case #1, the proposed")],
    "2022qr-C": [("One possible way is shown in the image above.", "For example, the dice can show 1, 2, 3, and 4.")],
    "2022qr-D": [("As seen above, if", "If")],
    "2022r1a-A": [("HELLOWORLD ⇒ HHELLLOWOORLLD", "[H]E[L]LOW[O]R[L]D ⇒ HHELLLOWOORLLD")],
    "2022r1b-A": [("Sample Case #2 is the image shown in the problem statement. The following are", "In Sample Case #2, the following are")],
    "2022r1c-A": [("consider the following three possible megatowers. (These are separate examples, not built from the same original towers.*", "consider the megatowers ABCCC, AAA, and ACBCC. (These are separate examples, not built from the same original towers.)"), ("The leftmost two", "The first two"), ("the rightmost", "the last")],
    "2022r1c-C": [("For example, as seen in the left image*", "")],
    "2022r2-A": [(" This is illustrated below (the red arrows represent shortcuts):", "")],
    "2022r2-B": [(" (shown in the left picture)", ""), (" (shown in the right picture)", ""), ("In Sample Case #2, the following pictures*", "")],
    "2022r2-C": [("Sample Case #1 is illustrated in the image above. Notice", "In Sample Case #1, notice")],
    "2022r2-D": [(" (illustrated in the statement)", "")],
    "2022r3-A": [(" (as seen above)", "")],
    "2022r3-B": [("Sample Case #2 is the one illustrated in the statement, with color 1 being yellow and color 2 being blue. The total number of players chosen as geese in this case", "In Sample Case #2, the total number of players chosen as geese")],
    "2022r3-C": [("Sample Case #1 is the image in the problem statement. It", "In Sample Case #1, it"), ("Sample Case #2 has the following layout*", ""), ("One of many valid answers is to assign mascots as indicated.", "In Sample Case #2, one of many valid answers is the one shown.")],
    "2022wf-A": [("Sample Case #1 is the one pictured in the problem statement. Alice's", "In Sample Case #1, Alice's")],
    "2022wf-C": [("Sample Case #4 is pictured below.", ""), ("Sample Case #5 is the one illustrated in the problem statement. In the parade route in the sample output, the", "In the parade route in the sample output for Sample Case #5, the")],
    "2022wf-D": [("Sample Case #1 is illustrated in the problem statement. There", "In Sample Case #1, there")],
    "2022wf-E": [("For example, the set of triangles depicted*", ""), ("On the other hand, each pair of*", ""), ("Sample Case #1 is illustrated below. Notice", "In Sample Case #1, notice"), ("Sample Case #2 is illustrated below. As", "In Sample Case #2, as")],
    "2023c-B": [("The following picture illustrates one possible scenario*", "Take Sample Case #1 below as an example."), ("explained and illustrated in", "explained in")],
    "2023c-D": [("Sample Case #1 is pictured above. In", "In Sample Case #1, in"), ("This additional Sample Case is pictured above. In", "In"), (" An example path that achieves that is shown in the picture.", "")],
    "2023d-A": [("As an example, the picture below illustrates a scenario", "As an example, Sample Case #1 has a scenario"), ("There are 2 possible overpasses shown.", "There are 2 possible overpasses."), ("explained and illustrated in", "explained in"), (" Sample Case #2 and Sample Case #3 are illustrated below.", "")],
    "ks2013b-E": [("Here's a an example game*", "")],
    "ks2014a-A": [("The above figure shows*", "")],
    "ks2014a-B": [("the arabic numerals like:", "the arabic numerals."), ("A to G as the picture below:", "A to G.")],
    "ks2014b-B": [(" like the following image:", ".")],
    "ks2015a-D": [("Note: This Google Doodle*", "")],
    "ks2015d-B": [("Here is an example:", "")],
    "ks2017d-C": [(", marked with a star", "")],
    "ks2018b-C": [(" as shown in the diagram below", "")],
    "ks2018d-B": [("Note that the input for Sample Case #1 produces the scenario depicted in the problem statement. The", "In Sample Case #1, the")],
    "ks2018g-C": [("In Sample Case #1, the cave is as depicted*", ""), ("• A cell with a positive integer x represents a potion*", ""), ("• A cell with a negative integer y represents a trap*", ""), ('• Mr. Raven\'s initial position is in the cell with*', ""), ("In this case, one of", "In Sample Case #1, one of")],
    "ks2019c-A": [("'E' or W", "'E' or 'W'"), ("Sample Case #1 corresponds to the top-left*", "")],
    "ks2019c-B": [("The sample cases are illustrated below.*", "")],
    "ks2020d-C": [("The trees for each sample case are*", ""), (" are shown below.", ":")],
    "ks2020f-C": [(" Here is an example of how the rooms are connected and labeled when S = 3:", "")],
    "ks2021a-B": [("Below you can find two examples*", ""), ("and three examples of invalid*", ""), ("Note that in the shape on the left*", ""), ("The first three L-shapes are shown*", "")],
    "ks2021e-B": [("Suppose that K = 4. Below*", ""), ("And here are four examples of invalid cuts", "Suppose that K = 4. These are examples of invalid cuts:"), ("In the first picture, the", "The"), ("In the second picture, the", "The"), ("In the third picture, the", "The"), ("• The fourth picture is*", ""), (" One of the possible series of cuts is as follows:", ""), (" at length 2", "")],
    "ks2021e-C": [(" like the one shown below", ""), (" In the crossword below, DO and ON are examples of words.", ""), (" In the example palindromic crossword below*", ""), ("Missing letters are represented as*", ""), (" (empty white cell in the example crossword)", "")],
    "ks2021f-C": [(", as shown in the picture below", "")],
    "ks2021f-D": [(" They are:", "")],
    "ks2021g-D": [("output the above quadrilateral", "output the quadrilateral")],
    "ks2022b-A": [(" as shown below", "")],
    "ks2022d-C": [(", as shown in the animation below", "")],
    "ks2022f-B": [("Consider the following diagram which is an example of a water container system:", "Consider this example of a water container system."), ("The following diagram illustrates the flow of the water in the system in different conditions:", "This is how the water flows in the system in different conditions."), ("As illustrated in the example above", "As in the example above")],
    "ks2022f-D": [("The meetings scheduled in all three*", "")],
    "ks2022g-B": [("The following picture illustrates Sample Case #1.*", ""), ("In this case, the yellow team has", "In Sample Case #1, the yellow team has"), ("In this case, both", "In Sample Case #1, both")],
}
# Sentences that only announce a picture.
CAPTION = re.compile(
    r"((To help visualize, )?here (is|are) (an? |the )?(visual |org )?(pictures?|illustrations?|diagrams?|charts?|representations?)|below is an illustration|"
    r"th(e|is|ese)( following)? (pictures?|images?|diagrams?|figures?)( below)?) [^.:]*[.:]",
    re.I,
)


def fetch(folder):
    """Downloads the index and every page of problems that is not in `folder` yet."""
    last = 0.0

    def get(url):
        nonlocal last
        time.sleep(max(0.0, last + 1.0 - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                return r.read()
        finally:
            last = time.time()

    robots = urllib.robotparser.RobotFileParser()
    robots.parse(get(f"{SITE}/robots.txt").decode().splitlines())
    folder.mkdir(parents=True, exist_ok=True)
    index = get(INDEX)
    (folder / "index.html").write_bytes(index)
    rounds = list(dict.fromkeys(re.findall(r'href="(\w+)/problems/"', index.decode())))
    for name in rounds:
        path, url = folder / f"{name}.html", f"{INDEX}{name}/problems/"
        if path.exists():
            continue
        if not robots.can_fetch(AGENT, url):
            sys.exit(f"robots.txt does not allow {url}")
        path.write_bytes(get(url))
        print("got", url, flush=True)


def matrix(m):
    """`[1, 0]` for a row of numbers, and `[[1, 0], [1, 1]]` for more of them."""
    rows = ["[" + ", ".join(cell.strip() for cell in row.split("&")) + "]" for row in m[1].split("\\\\") if row.strip()]
    return rows[0] if len(rows) == 1 else f"[{', '.join(rows)}]"


def tidy_math(tex):
    """`plain_math` for the commands that only these pages have."""
    tex = re.sub(r"\\color\s*\{\w+\}|\\vphantom\s*\{\w*\}", "", tex)
    tex = re.sub(r"\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}", matrix, tex, flags=re.S)
    tex = re.sub(r"\\overset\s*\{(\\text\{\w+\}|[^{}]*)\}\s*\{\\Longrightarrow\}", r" \1 \\to ", tex)
    for name, sign in {"ell": "ℓ", "enspace": " ", "iff": r"\text{ if and only if }", "Pr": r"\text{Pr}", "lvert": "|", "rvert": "|", "Longrightarrow": r"\Rightarrow "}.items():
        tex = re.sub(rf"\\{name}(?![a-zA-Z])", lambda m: sign, tex)
    tex = re.sub(r"\\underline\s*\{([^{}]*)\}", rf"{LIT}\1{UNLIT}", tex)
    # A factorial that equals something is not the sign "is not".
    return plain_math(tex).replace("!= ", "!\u2060 = ")


def squeezed(text):
    """A line of prose as a browser shows it: hard spaces are spaces, and any run of them is one."""
    return re.sub(r"\s+", " ", text).strip()


def raised(m):
    """`10^18` with raised letters. Kept where the mark is no power, as in `a ^ b`."""
    return m[1] + script(m[2].strip("()") if re.fullmatch(r"\([\w+-]+\)", m[2]) else m[2], UP, "^")


# Monospaced text whose blanks count: values as they are read or printed, and an answer with more than one value in it.
SPACED = re.compile(r"(?!.*\bm/s)(?!\w+ [-+*/%] )(?!0 1 2 3 4 5)(?!.* in move$)[-+*/.\w]+( [-+*/.\w]+)+|Case #\w: (?!\w$).*\S")


def prose(text):
    """A line with its marks taken out and its signs in the notation of the game."""
    out = []
    parts = re.split(f"({CODE}[^{PLAIN}]*{PLAIN}?)", text)
    for i, part in enumerate(parts):
        if i % 2:
            part = re.sub(r"_\{(\w+)\}", r"_\1", part.strip(CODE + PLAIN))
            core = part.strip()
            # A lone sign would be lost in the sentence: `.` becomes '.'.
            # Not so if it touches a name, as in `(`E₁`|`E₂`)`, or has quotes of its own.
            alone = not re.search(r"[\w₀-₉'\"]$|\.\.\.$", out[-1]) and not re.match(r"[A-Z'\"]|\.\.\.", parts[i + 1])
            if core and alone and core != "..." and len(core) <= 8 and not re.search(r"[^\W_]|^['\"]", core):
                part = part.replace(core, f"'{core}'")
            # So are the ends of `1 001 0 0`, and of a letter in the plural.
            elif alone and re.search(r"\w", "".join(parts[::2])) and SPACED.fullmatch(core) or re.fullmatch(r"\w", core) and re.match(r"s\b", parts[i + 1]):
                part = part.replace(core, f"'{core}'" if len(core) == 1 else f'"{core}"')
        else:
            part = part.replace("<=", "≤").replace(">=", "≥").replace("!=", "≠")
            part = re.sub(r"(?<=[\w)])([≤≥≠])(?= )", r" \1", part)
            part = re.sub(r"(?<=\S) <(?=[A-Z][^<>]*$|[A-Z][^<>]* [<≤])", " < ", part)
            part = re.sub(r"\b([A-Z]|[1-9]\d*)x(?=([A-Z]|\d+)\b)", r"\1×", part)
            part = re.sub(r"(?<=[\s\w,)])\s*--\s*(?=[\s\w(])", " — ", part)
            part = re.sub(r"([\w)])\^(-?\d+|[a-zA-Z]\b|\([\w+-]+\))", raised, part)
        out.append(part)
    return "".join(out)


class Statement(HTMLParser):
    """Takes a statement apart. `parts` gets, in the order of the page:
    ("head", text)    a heading
    ("line", text, whether all of it is monospaced)
    ("gap",)          the end of a paragraph
    ("picture",)      a picture that is left out
    ("block", text)   preformatted lines
    ("sample", text)  an input or an output
    ("talk", who, text)  a line of an interaction with the judge
    """

    BREAKS = {"p", "div", "ul", "ol", "li", "table", "tr", "td", "th", "h2", "h3", "h4", "blockquote", "figure", "hr", "center", "tbody", "thead"}
    NAMES = {"sample-interaction-judge-output-test": "Judge", "sample-interaction-solution-output-test": "Solution"}
    SLOTS = {"sample-interaction-judge-note": "note", "sample-interaction-solution-note": "note", "sample-interaction-block-section-label": "label"}

    def __init__(self, look=""):
        super().__init__()
        self.look = look
        self.parts, self.line, self.pictures = [], "", 0
        self.code = 0
        self.pre = None  # the class of the open <pre>, or nothing
        self.fresh = False  # whether nothing of the <pre> was read yet
        self.scripts = []  # where the open <sub> and <sup> begin in the line
        self.lists, self.mark = [], ""
        self.skipped = None  # the tag whose content is left out, and how many of its name are open
        self.rows = None  # the cells of the open table
        self.sample_cell = False
        self.slot = None

    def handle_starttag(self, tag, attrs):
        kind = dict(attrs).get("class") or ""
        if self.skipped:
            self.skipped[1] += tag == self.skipped[0]
            return
        if tag in ("style", "script") or kind in ("sample-header", "sample-interaction-header", "sample-interaction-judge-solution-labels"):
            self.skipped = [tag, 1]
        elif tag == "img":
            self.pictures += 1
            if self.rows is None and self.pre is None:
                self.flush()
                self.parts.append(("picture",))
        elif tag == "br":
            if self.pre is None:
                self.flush(broken=True)
            else:
                self.line, self.fresh = self.line + "\n", False
        elif tag == "pre":
            self.flush()
            self.pre, self.fresh = kind, True
        elif tag in ("sub", "sup"):
            self.scripts.append((tag, len(self.line)))
        elif tag == "code":
            self.code += 1
            self.put(CODE if self.code == 1 else "")
        elif tag == self.look:
            self.put(LIT)
        elif tag in self.BREAKS and self.pre is None:
            self.flush()
            self.gap()
            if tag == "ul":
                self.lists.append(None)
            elif tag == "ol":
                self.lists.append(int(dict(attrs).get("start") or 1))
            elif tag == "li":
                # Lists within lists have marks of their own.
                inner = len(self.lists) > 1
                self.mark = "– " if inner else "• "
                if self.lists and self.lists[-1] is not None:
                    self.lists[-1] = int(dict(attrs).get("value") or self.lists[-1])
                    self.mark = f"{self.lists[-1]}{')' if inner else '.'} "
                    self.lists[-1] += 1
            elif tag == "table":
                self.rows = []
                self.sample_cell = False
            elif tag == "tr" and self.rows is not None:
                self.rows.append([])
            elif tag in ("td", "th") and self.rows is not None:
                self.rows = self.rows or [[]]
                self.rows[-1].append([])
            elif kind in self.SLOTS:
                self.slot = self.SLOTS[kind]

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ("br", "img", "hr"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.skipped:
            self.skipped[1] -= tag == self.skipped[0]
            if not self.skipped[1]:
                self.skipped = None
            return
        if tag == "br":
            self.handle_starttag(tag, [])
        elif tag == "pre" and self.pre is not None:
            self.end_pre()
        elif tag in ("sub", "sup"):
            if self.scripts:
                self.end_script()
        elif tag == "code":
            if self.code == 1:
                self.put(PLAIN)
            self.code = max(0, self.code - 1)
        elif tag == self.look:
            # A bold letter is only a variable.
            head, mark, inner = self.line.rpartition(LIT)
            if tag == "b" and mark and re.fullmatch(r"[A-Za-z][^\sA-Za-z\d]*", inner):
                self.line = head + inner
            else:
                self.put(UNLIT)
        elif tag in ("h2", "h3", "h4") and self.pre is None:
            if text := squeezed(self.line):
                self.parts.append(("head", text))
            self.line = ""
        elif tag in self.BREAKS and self.pre is None:
            self.flush()
            self.gap()
            if tag in ("ul", "ol") and self.lists:
                self.lists.pop()
            elif tag == "table" and self.rows is not None:
                self.end_table()
            elif tag == "div":
                self.slot = None

    def handle_data(self, data):
        if not self.skipped:
            # The line end right behind <pre> does not count.
            self.put(data.replace("\r", "").removeprefix("\n") if self.fresh else data)
            self.fresh = False

    def put(self, text):
        self.line += text

    def gap(self):
        if self.parts and self.parts[-1] != ("gap",):
            self.parts.append(("gap",))

    def flush(self, broken=False):
        """Ends a line. `broken` is a line break within a paragraph."""
        raw, self.line, self.scripts = self.line, "", []
        # Monospaced text goes on in the next line.
        if self.code:
            raw, self.line = raw + PLAIN, CODE
        hard = raw.replace("\xa0", "\x05")
        bare = re.sub(f"{CODE}[^{PLAIN}]*{PLAIN}", "", hard)
        mono = CODE in raw and not re.search(r"[^\s\x05,.]", bare)
        text = re.sub(r"[^\S\x05]+", " ", hard)
        # A browser shows no blanks at either end of a line, wherever the marks are.
        text = re.sub(rf"^[ {CODE}{LIT}]+|[ {PLAIN}{UNLIT}]+$", lambda m: m[0].replace(" ", ""), text).replace("\x05", " ")
        if not text.strip(f" {CODE}{PLAIN}"):
            if mono and broken and self.rows is None:
                self.parts.append(("line", "", True))
            return
        if self.slot:
            self.parts.append(("talk", self.slot, squeezed(text)))
        elif self.rows is not None and self.rows and self.rows[-1]:
            self.rows[-1][-1].append(text)
        else:
            self.parts.append(("line", self.mark + (text if mono else squeezed(text)), mono and not self.mark))
            self.mark = ""

    def end_script(self):
        tag, start = self.scripts.pop()
        inner, before = self.line[start:], self.line[:start]
        core = squeezed(inner.replace(CODE, "").replace(PLAIN, "").replace(LIT, "").replace(UNLIT, ""))
        if tag == "sup" and core in ("st", "nd", "rd", "th"):
            core = core if before[-1:].isdigit() else f"-{core}"
        elif re.search(f"[{''.join(UP.values())}{''.join(DOWN.values())}]", core.replace("*", "")):
            # A script within a script.
            core = f"^({core})" if tag == "sup" else f"[{core}]"
        elif core:
            core = script(core, UP, "^") if tag == "sup" else script(core, DOWN, "_")
        self.line = before.rstrip() + core if core[:1] in "_[^" and not self.pre else before + core

    def end_pre(self):
        kind, self.pre = self.pre, None
        text, self.line = self.line, ""
        text = text.replace("\r", "")
        if kind in self.NAMES:
            self.parts += [("talk", self.NAMES[kind], line.rstrip()) for line in text.strip("\n").split("\n")]
        elif kind.startswith("sample-content"):
            self.parts.append(("sample", text))
        elif kind == "io-content":
            self.parts.append(("sample", re.sub(r"\n\s*\Z", "\n", text)))
        else:
            self.parts.append(("block", text))

    def end_table(self):
        """A table as a block with straight columns. The cells of a sample are an input and an output."""
        rows, self.rows = self.rows, None
        cells = [cell for row in rows for cell in row if cell]
        if len(cells) == 2 and all(cell[0].startswith(CODE) for cell in cells):
            self.parts += [("sample", "".join(re.sub(f"[{CODE}{PLAIN}]", "", line).strip() + "\n" for line in cell)) for cell in cells]
            return
        # Cells with as many lines as their neighbors are columns, and otherwise a cell is one line.
        lines = []
        for row in rows:
            row = [[squeezed(prose(formulas(re.sub(f"[{CODE}{PLAIN}]", "", line)))) for line in cell] or [""] for cell in row]
            high = {len(cell) for cell in row}
            lines += map(list, zip(*row)) if len(high) == 1 else [[" ".join(cell) for cell in row]]
        rows = [row for row in lines if any(row)]
        if rows:
            wide = [max(len(row[i]) if i < len(row) else 0 for row in rows) for i in range(max(map(len, rows)))]
            self.parts.append(("block", "\n".join("   ".join(c.ljust(w) for c, w in zip(row, wide)).rstrip() for row in rows)))


def formulas(text):
    return re.sub(r"\${3,4}([^$].*?)\${3,4}", lambda m: tidy_math(m[1]), text, flags=re.S)


def lit(text):
    """Letters whose look has a meaning, in brackets."""
    return re.sub(rf"{LIT}\s*{UNLIT}", "", text).replace(LIT, "[").replace(UNLIT, "]")


def block(text):
    """Preformatted lines without the empty ones around them and without a common margin. A single line is a paragraph."""
    text = re.sub(f"[{CODE}{PLAIN}]", "", lit(formulas(text))).replace("\xa0", " ").replace("\u2060", "").expandtabs()
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    margin = min((len(line) - len(line.lstrip()) for line in lines if line), default=0)
    lines = [line[margin:] or " " for line in lines]
    return "\n".join(lines)


def paragraph(text):
    text = text.translate({0x2060: None, 0x200B: None, 0x2212: "-", 0x2026: "..."})
    text = squeezed(lit(prose(formulas(text))).replace("\u2060", ""))
    text = re.sub(r" ([,;])(?= |$)", r"\1", text)
    text = re.sub(r"(?<=[^\s.]) \.(?= [A-Z]|$)", ".", text)
    return re.sub(r"\( (?=\w)", "(", text)


def paragraphs(parts):
    """The paragraphs of a section, with the marks HEAD and SEEN. Monospaced lines that follow each other are one block."""
    out, lines, talk = [], [], []

    def end():
        if lines:
            text = "\n".join(lines)
            out.append(block(text) if "\n" in text.strip("\n") else paragraph(text.strip("\n")))
            lines.clear()
        if talk:
            out.append("\n".join(talk))
            talk.clear()

    for part in parts:
        if part[0] == "line" and part[2]:
            lines.append(part[1])
            continue
        if part[0] == "talk":
            text = part[2] if part[1] in Statement.NAMES.values() else paragraph(part[2])
            talk.append({"note": f"  ({text})", "label": text if text[-1] in ".!?)" else f"{text}:"}.get(part[1], f"{part[1]}: {text}"))
            continue
        if part[0] == "gap" and talk:
            continue
        end()
        if part[0] == "picture" and out:
            out[-1] += SEEN
        if part[0] == "line":
            out.append(paragraph(part[1]))
        elif part[0] == "block":
            out.append(block(part[1]))
        elif part[0] == "head":
            out.append(HEAD + part[1] + ("" if part[1][-1] in "!?" else ":"))
    end()
    out = [SAID.sub("", p).strip(" " if "\n" not in p else "") for p in out if not re.match(CONTEST, p)]
    out = [p.replace(ASKED, "Flush your output after every line, or the judge may never get to see it.") for p in out]
    return [p for p in out if p.strip(f" .,;{SEEN}") or p == "..."]


def worded(pid, texts, used):
    """The paragraphs without what they say about pictures that are left out. `used` gets the entries of WORDS that fit."""
    out = []
    for text in texts:
        for old, new in WORDS.get(pid, []):
            was, text = text, re.sub(re.escape(old[:-1]) + f"[^{SEEN}]*" if old[-1] == "*" else re.escape(old), lambda m: new, text)
            if text != was:
                used.add(old)
        if "\n" not in text:
            text = " ".join(part for part in re.split(r"(?<=[.:!?]) (?=[A-Z(\"])", text) if not CAPTION.fullmatch(part.rstrip(SEEN)))
        out.append(text)
    out = [text for text in out if re.search(rf"[^\s•–{HEAD}{SEEN}]", text)]
    # A heading goes with the text under it.
    out = [text.lstrip(HEAD) for text, after in zip(out, [*out[1:], HEAD]) if text[0] != HEAD or after[0] != HEAD]
    for i, text in enumerate(out):
        # A colon needs something after it.
        if SEEN in text and (i + 1 == len(out) or "\n" not in out[i + 1] and not re.match(r"[•–\d]", out[i + 1])):
            text = re.sub(rf":{SEEN}+$", ".", text)
        out[i] = text.replace(SEEN, "").strip(" " if "\n" not in text else "")
    return out


def section(head):
    """Which part of the problem a heading begins, and for a test set its name. None if it belongs to the part before it."""
    low = head.lower()
    if low in ("input", "output"):
        return low, ""
    if low == "input and output":
        return "both", ""
    if low.startswith("limits"):
        return "limits", ""
    if low.startswith(("sample", "additional sample")):
        return "after", ""
    if m := re.match(r"l?((?:first |second )?(?:small|large)) (?:dataset|input)( \d)?|l?(test set \d)", low):
        return "limits", (m[3] or f"{m[1]} dataset{m[2] or ''}").capitalize()
    if re.fullmatch(SKIPPED, low):
        return "skipped", ""
    return None


def rules(lines):
    """The rules among the limits, and the time and the memory they allow."""
    out, ms, mb = [], [], []
    under = None
    for text in lines:
        listed = text.startswith(("• ", "– "))
        text = re.sub(r"^[•–] ", "", text.replace("\n", "; "))
        while m := re.search(r"Time limit[^:]*: *(\S+) seconds[^.(]*\.?(?: *\(10 seconds per test run\.\))?", text):
            ms += [int(m[1]) * 1000] if m[1].isdigit() else []
            text = text[: m.start()] + text[m.end() :]
        while m := re.search(r"Memory limit[^:]*: *(\d+) *GB\.?", text):
            mb.append(int(m[1]) * 1024)
            text = text[: m.start()] + text[m.end() :]
        text = squeezed(text)
        if not re.search(r"\w", text) or re.match("There is only one test set which", text):
            continue
        if text.endswith((".", ",", ";")) and not re.search(r"(?<!\.)\. |\.\.$", text):
            text = text[:-1]
        # `For at most 10 cases:` is one rule with the bounds under it. If the first of them is a point of a list, all are.
        if text.endswith(":"):
            under = []
            out.append(text)
        elif under is not None and (not under or listed == under[0] and (listed or re.search("[=<≤]", text) and not text.startswith("For "))):
            out[-1] += ("; " if under else " ") + text
            under.append(listed)
        else:
            under = None
            out.append(text)
    return out, ms, mb


def problem(pid, raw, stats):
    """One problem from its part of the page, and the part with its statistics."""
    look, old, new = LOOKS.get(pid, ("", "", ""))
    reader = Statement(look)
    text = raw.split('<div class="statement">', 1)[1]
    for before, after in FIXES.get(pid, []):
        text, n = re.subn(r"(?<![A-Za-z])" + r"\s+".join(map(re.escape, before.split())), lambda m: after, text)
        assert n, f"{pid} has no {before!r} any more"
    count = iter(range(1000))
    text = re.sub(r"<svg.*?</svg>|<img[^>]*>", lambda m: DRAWN.get(pid, {}).get(next(count), "<img>"), text, flags=re.S)
    text = re.sub(r'<span class="io-table-header">(Input|Output)( \d| (to|of) your program)?</span>', "", text)
    reader.feed(re.sub(r"<b>([#.*@]{1,3})</b>", r"<code>\1</code>", text))
    reader.close()
    reader.flush()

    # The parts of the page by section. Test sets are a section each.
    now, name = "story", ""
    found = {key: [] for key in ("story", "input", "output", "both", "after", "skipped")}
    limits, samples = [], []
    for part in reader.parts:
        if part[0] == "head":
            begun = section(part[1])
            if begun:
                now, name = begun
                if now == "limits":
                    limits.append((name, []))
                # What belongs to a second sample would contradict the first.
                if part[1].lower().startswith("additional sample"):
                    found["after"].append(("head", re.sub(r"(?i)^additional samples? *-? *(.*)", lambda m: f"Additional sample ({m[1].lower()})" if m[1] else "Additional sample", part[1])))
                elif part[1].lower().startswith("sample interaction"):
                    found["after"].append(("head", "Sample interaction"))
                continue
            if now == "limits" or now == "skipped":
                now = "story"
            if re.fullmatch(SILENT, part[1].lower()):
                continue
        if part[0] == "talk":
            now = "after"
        if part[0] == "sample":
            samples.append(part[1])
            now = "after"
        elif now == "limits":
            limits[-1][1].append(part)
        else:
            found[now].append(part)

    used = set()

    def texts(key):
        out = worded(pid, paragraphs(found[key]), used)
        if old:
            out = [p.replace(old, new) for p in out]
        return out

    names = [n for n, _ in limits if n]
    solved = re.findall(r"<h3>Test set (\d+): (\d+) correct solutions? \(([\d.]+)% solve rate\)", stats)
    names += [f"Test set {k + 1}" for k in range(len(names), len(solved))]
    allowed, ms, mb = [], [], []
    for n, parts in limits:
        got, times, sizes = rules(paragraphs(parts))
        allowed += [[rule, n or ("All test sets" if len(names) > 1 else [*names, "The only test set"][0])] for rule in got]
        ms, mb = ms + times, mb + sizes
    interactive = bool(found["both"])
    result = {
        "title": html.unescape(re.search(r"<h2>\w+\. (.*?)</h2>", raw, re.S)[1]).strip(),
        "story": texts("story") + texts("after"),
        "input": "\n\n".join(texts("both" if interactive else "input")),
        "output": "\n\n".join(texts("output")),
        "limits": allowed,
        "time_ms": max(ms, default=None),
        "mem_mb": max(mb, default=None),
        "samples": [list(pair) for pair in zip(samples[::2], samples[1::2], strict=True)],
        "sets": [{"name": n, "points": None, "solved": int(s[1]) if s else None, "tried": None, "rate": float(s[2]) if s else None} for n, s in zip(names, solved + [None] * len(names))],
        "pictures": reader.pictures,
        "interactive": interactive,
    }
    if unused := [old for old, _ in WORDS.get(pid, []) if old not in used]:
        sys.exit(f"{pid} does not say {unused[0]!r} any more")
    return result


def people(sets):
    """How many took part in a round: the number that gives all of its solve rates, or nothing."""
    low, high = 0.0, float("inf")
    for s in sorted((s for s in sets if s["solved"]), key=lambda s: -s["solved"]):
        a, b = s["solved"] * 100 / (s["rate"] + 0.05), s["solved"] * 100 / max(s["rate"] - 0.05, 0.01)
        if max(low, a) <= min(high, b):
            low, high = max(low, a), min(high, b)
    return max(round((low + high) / 2), *(s["solved"] or 0 for s in sets)) if high < float("inf") else None


def problems_of(path):
    page = path.read_text()
    title = html.unescape(re.search(r"<title>(.*?) problems", page)[1])
    start = "" if "Code Jam" in title or "Farewell" in title else "Kick Start " if path.stem.startswith("ks") else "Code Jam "
    year = int(re.search(r"\d{4}", path.stem)[0])
    pieces = re.split(r'<div class="problem[^"]*" id="([^"]+)">', page)
    pieces = dict(zip(pieces[1::2], pieces[2::2]))
    out = {}
    for letter, raw in pieces.items():
        if letter.startswith(("analysis-", "stats-")):
            continue
        pid = f"{path.stem}-{letter}"
        out[pid] = {"round": path.stem, "contest": start + title, "year": year, "letter": letter} | problem(pid, raw, pieces.get(f"stats-{letter}", ""))
    sets = [s for p in out.values() for s in p["sets"]]
    tried = people(sets) if sets else None
    for s in sets:
        s["tried"] = tried if s["solved"] is not None else None
    return out


def faults(p):
    """What looks wrong in a problem, as short lines."""
    texts = {f"story {i}": t for i, t in enumerate(p["story"])}
    texts |= {f"{k} {i}": t for k in ("input", "output") for i, t in enumerate(p[k].split("\n\n") if p[k] else [])}
    texts |= {f"limit {i}": t for i, (t, _) in enumerate(p["limits"])} | {"title": p["title"]}
    for where, text in texts.items():
        if m := re.search(r"</?(?:[abipu]|br|div|sub|sup|code|pre|li|[uo]l|h\d|span|img|t[drh]|table)\b[^<]*>|&[#\w]+;|\$(?!\d)|\\[a-zA-Z]{2,}|[{}]_|[_^]\{|[\ue000-\ue005\x00-\x08\xa0\u2060�]", text):
            yield f"{where}: left over {m[0]!r} in {text[max(0, m.start() - 30) : m.end() + 30]!r}"
        if "\n" not in text and "  " not in text and (text != text.strip() or re.search(r" [,;](?: |$)|\( |\w \.(?: |$)", text)):
            yield f"{where}: spacing {text[:80]!r}"
        if "\n\n" in text or not text.strip():
            yield f"{where}: empty"
    for k in ("story", "input", "output", "limits", "samples", "sets", "time_ms", "mem_mb"):
        if not p[k] and not (p["interactive"] and k in ("output", "samples")):
            yield f"no {k}"


def main():
    if "--pages" not in sys.argv[:-1]:
        sys.exit(__doc__)
    pages = pathlib.Path(sys.argv[sys.argv.index("--pages") + 1])
    if "--fetch" in sys.argv:
        fetch(pages)
    out = {}
    for path in sorted(pages.glob("*.html")):
        if path.stem != "index":
            out |= problems_of(path)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(out)} problems of {len({p['round'] for p in out.values()})} rounds, {OUT.stat().st_size // 1024} KB")
    print(f"{sum(p['interactive'] for p in out.values())} are interactive, {sum(p['pictures'] > 0 for p in out.values())} had pictures")
    if "--check" in sys.argv:
        for pid, p in out.items():
            for line in faults(p):
                print(pid, line)


if __name__ == "__main__":
    main()
