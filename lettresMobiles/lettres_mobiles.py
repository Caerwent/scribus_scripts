
import scribus
import logging
import csv
import traceback
import re
import os
from pathlib import Path
import math
import random

def loadFont(styleName, fontName, fontSize) :
    localFontName = fontName
    try :
        scribus.createCharStyle(name=styleName,font=localFontName, fontsize=fontSize)
    except Exception as e :
        localFontName= "Arial Regular"
        scribus.messageBox("Error", f"Error: {e} \n La font {fontName} n'a pas été trouvée, utilisation de {localFontName}.")
        try :
            scribus.createCharStyle(name=styleName,font=localFontName, fontsize=fontSize)
        except Exception as e2 :
            localFontName = result = list(filter(lambda x: x.startswith('Arial'), scribus.getFontNames()))[0]
            scribus.messageBox("Error", f"Error: {e} \n La font Arial Regular n'a pas été trouvée, utilisation de la font {localFontName}.")
            scribus.createCharStyle(name=styleName,font=localFontName, fontsize=fontSize)
    return localFontName

class CsvCreator(object):
    def __init__(self):
        self.imagePath = ""
        self.targetCsvFile = None
        self.validImages = [".jpg",".gif",".png",".tga", ".webp"]
        self.imagesFiles = []

    def findImagesFromPath(self) :
        self.imagePath = scribus.fileDialog("Select image directory","","",False,False,True)
        self.imagesFiles = []
        for f in os.listdir(self.imagePath):
            for ext in self.validImages :
                if f.lower().endswith(ext):
                    self.imagesFiles.append(os.path.join(self.imagePath,f))

    def createCsvFile(self, headers) :
        self.findImagesFromPath()
        inputFileName = scribus.fileDialog('Save as CSV file',  "*.csv", 'lettresMobiles.csv', issave=True)
        if inputFileName != "":
            try:
                with open(inputFileName, 'w', encoding='UTF8', newline='') as csvfile:
                    csvWriter = csv.writer(csvfile, delimiter=';', quoting=csv.QUOTE_NONE)

                    scribus.progressReset()
                    scribus.progressTotal(len(self.imagesFiles))
                    csvWriter.writerow(headers)
                    i=1
                    for image in self.imagesFiles :
                        scribus.progressSet(i)
                        i+=1
                        filebasename =Path(image).stem.replace("_"," ").lower()
                        row = ["",filebasename,image]
                        csvWriter.writerow(row)
                    scribus.progressReset()

            except Exception as e :
                scribus.messageBox("processCrosswords", "Error: %s"%e)
                logging.exception(e)
                scribus.progressReset()
        scribus.messageBox("processCrosswords",f"File created : {os.path.abspath(inputFileName)}")
        return inputFileName

class Letters(object):
    def __init__(self):
        self.headers=[]

        self.currentPage=1

        self.headers = ["Page", "Mot", "Image"]
        self.indexPage=0
        self.indexWord=1
        self.indexImage=2
        self.indexWordFormatted = 0

        scribus.gotoPage(self.currentPage)

        self.letterCellWidth = 15
        self.letterCellHeightNormal = 12
        self.letterCellHeight = 12
        self.letterCellHeightBig = 18
        self.charScissors = u"\u2702" #"✂"
        self.charPencil = u"\u270e" #"🖉"
        self.hasScript = False
        self.isBZH = True

        # 1 : mot sous l'image + tableau ligne écriture, ligne collage capitales
        # 2 : mot sous l'image + tableau ligne écriture, ligne collage capitales et minuscules
        # 3 : mot sous l'image + tableau ligne écriture, ligne collage minuscules et cursif
        self.mode=1

        # character styles
        self.cStyleWordRef = "char_style_word_ref"
        self.cStyleWordRefSmall = "char_style_word_ref_small"
        self.cStyleLetterUpper = "char_style_letter_upper"
        self.cStyleLetterUpperBig = "char_style_letter_upper_big"
        self.cStyleLetterLower = "char_style_letter_lower"
        self.cStyleLetterScript = "char_style_letter_script"
        self.cStyleLetterSymbols = "char_style_letter_symbols"
        # paragraph styles
        self.pStyleWordRef = "char_style_word_ref"
        self.pStyleWordRefSmall = "char_style_word_ref_small"
        self.pStyleWordRefWidth = "char_style_word_ref_width"
        self.pStyleLetterUpper = "char_style_letter_upper"
        self.pStyleLetterUpperBig = "char_style_letter_upper_big"
        self.pStyleLetterLower = "char_style_letter_lower"
        self.pStyleLetterScript = "char_style_letter_script"
        self.pStyleLetterSymbols = "char_style_letter_symbols"

        #police utilisee pour le mot de reference
        self.cFontRef = "Comic Sans MS Regular"
        # police utilisee pour les lettre
        self.cFont = "Arial Bold"
        # font utilisee pour le cursif
        self.cFontScript = "Belle Allure GS Gras" #"Script Ecole 2 Regular"
        # probleme avec la police Belle Allure : il faut ajouter un espace apres certaines lettre a boucle
        # mettre une liste vide pour une autre police
        self.belleAllureSpace = ["o", "b", "v", "w"]
        # police utilisee pour les symboles crayon et ciseaux
        self.cFontSymbols = "DejaVu Sans Bold"

        self.colorIcon = "colorIcon"
        self.defaultColor = "defaultColor"
        self.color1 = "color1"
        self.color2 = "color2"
        self.color3 = "color3"
        self.color4 = "color4"
        self.color5 = "color5"
        #fonts = scribus.getFontNames()
        #scribus.messageBox("processCrosswords", f"Fonts: { [elt for elt in fonts if elt.startswith('Belle')  ] }")
        scribus.defineColorRGB(self.color1, 0, 0, 255)
        scribus.defineColorRGB(self.color2, 25, 82, 16)
        scribus.defineColorRGB(self.color3, 171, 30, 0)
        scribus.defineColorRGB(self.color4, 147, 81, 22)
        scribus.defineColorRGB(self.color5, 125, 60, 152 )
        scribus.defineColorRGB(self.colorIcon, 255, 0, 0)
        scribus.defineColorRGB(self.defaultColor, 0, 0, 0)

        self.imagePath = None
        self.imageAlbumPath = None
        self.imageAlbumPosition = (0,0)
        self.imageAlbumSize = (0,0)
        self.masterPage = "grille_mots_ecole"

        self.csvData = []
        self.bzh_chars = [["c'h", "c"],["c’h", "c"],["ch", "q"]]
        self.nbPlayers = 0

        self.pointToMillimeter = 0.352777778

        self.cFontRef = loadFont(self.cStyleWordRef, self.cFontRef, 18.0)
        self.cFontRefSmall = loadFont(self.cStyleWordRefSmall, self.cFontRef, 14.0)
        self.cFont = loadFont(self.cStyleLetterUpper, self.cFont, 22.0)
        self.cFont = loadFont(self.cStyleLetterUpperBig, self.cFont, 24.0)
        self.cFont = loadFont(self.cStyleLetterLower, self.cFont, 22.0)
        self.cFontScript = loadFont(self.cStyleLetterScript, self.cFontScript, 14.0)
        self.cFontSymbols = loadFont(self.cStyleLetterSymbols, self.cFontSymbols, 18.0)


        scribus.createParagraphStyle(name=self.pStyleWordRef,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleWordRef)
        scribus.createParagraphStyle(name=self.pStyleWordRefSmall,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleWordRefSmall)
        scribus.createParagraphStyle(name=self.pStyleWordRefWidth,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_LEFT, charstyle=self.cStyleWordRef)

        scribus.createParagraphStyle(name=self.pStyleLetterUpper,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleLetterUpper)
        scribus.createParagraphStyle(name=self.pStyleLetterUpperBig,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleLetterUpperBig)
        scribus.createParagraphStyle(name=self.pStyleLetterLower,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleLetterLower)
        scribus.createParagraphStyle(name=self.pStyleLetterScript,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleLetterScript)
        scribus.createParagraphStyle(name=self.pStyleLetterSymbols,  linespacingmode=1,linespacing=0,alignment=scribus.ALIGN_CENTERED, charstyle=self.cStyleLetterSymbols)



        self.marginTop, self.marginStart, self.marginEnd, self.marginBottom = scribus.getPageMargins()
        self.pageWidth, self.pageHeight = scribus.getPageSize()
        self.headerOffset=0


        #selectedWordFont=scribus.itemDialog("Font", "Choose a Font", scribus.getFontNames())
        #scribus.messageBox("processCrosswords", "Fonts: %s"%scribus.getFontNames())
        #if wordFont != None :
        #    self.cFontWord=wordFont
        #try :
        #    scribus.createCharStyle(name=self.cStyleWord,font=self.cFontWord, fontsize=wordFontSize)
        #except Exception as e :
        #    scribus.messageBox("processCrosswords", "Error: %s \n Use default font."%e)
        #    self.cFontWord = "DejaVu Sans Condensed Bold"
        #    try :
        #        scribus.createCharStyle(name=self.cStyleWord,font=self.cFontWord, fontsize=wordFontSize)
        #    except Exception as e2 :
        #        self.cFontWord =scribus.getFontNames()[0]
        #        scribus.createCharStyle(name=self.cStyleWord,font=self.cFontWord, fontsize=wordFontSi




    def _check_bzh(self, word):
        formatted = word.replace(self.bzh_chars[0][0], self.bzh_chars[0][1])
        formatted = formatted.replace(self.bzh_chars[1][0], self.bzh_chars[1][1])
        formatted = formatted.replace(self.bzh_chars[2][0], self.bzh_chars[2][1])
        return formatted

    def _uncheck_bzh(self, char) :
        if char ==  self.bzh_chars[0][1] :
            return self.bzh_chars[0][0]
        if char ==  self.bzh_chars[1][1] :
            return self.bzh_chars[1][0]
        if char ==  self.bzh_chars[2][1] :
            return self.bzh_chars[2][0]
        return char

    def resizeImageFrameObj(self, obj):
        frameW, frameH = scribus.getSize(obj)
        scribus.setScaleImageToFrame(scaletoframe=1, proportional=0, name=obj)
        fullX, fullY = scribus.getImageScale(obj)
        scribus.setScaleImageToFrame(scaletoframe=1, proportional=1, name=obj)
        scaleX, scaleY = scribus.getImageScale(obj)

        imageW = frameW * (scaleX / fullX)
        imageH = frameH * (scaleY / fullY)

        imageY = (frameH - imageH) / 2.0
        imageX = (frameW - imageW) / 2.0

        scribus.setImageOffset(imageX/self.pointToMillimeter, imageY/self.pointToMillimeter, obj)

    def checkHeader(self, headers) :
        for header in self.headers :
            if header not in headers :
                scribus.messageBox('Error', f"Header {header} from CSV file is not compatible {self.headers}")
                sys.exit(1)

    def loadCsvDataFile(self) :
        self.csvData = []
        csvfileName = scribus.fileDialog("Open CSV data file", "*.csv")
        if csvfileName != "":
            try:
                csvPath = os.path.dirname(os.path.abspath(csvfileName))
                resp=scribus.messageBox("Langue", "Gérer les lettres pour le Breton ?",     icon=scribus.ICON_NONE, button1=scribus.BUTTON_YES,     button2=scribus.BUTTON_NO)
                self.isBZH = resp==scribus.BUTTON_YES
                # Load file contents
                with open(csvfileName, newline='', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile, delimiter=';', quoting=csv.QUOTE_NONE)
                    self.checkHeader( reader.fieldnames)
                    for row in reader:
                        filteredRow = [ row[key] for key in row.keys() if key in self.headers ]
                        if(self.isBZH) :
                            filteredRow[self.indexWord] = [self._check_bzh(filteredRow[self.indexWord]), filteredRow[self.indexWord]]
                        else :
                            filteredRow[self.indexWord] = [filteredRow[self.indexWord], filteredRow[self.indexWord]]
                        if filteredRow[self.indexImage] != "" and not os.path.isabs(filteredRow[self.indexImage]) :
                            filteredRow[self.indexImage] = os.path.join(csvPath, filteredRow[self.indexImage] )
                        self.csvData.append(filteredRow)
            except Exception as e :
                scribus.messageBox("CSV", "Error processing file %s"%e)
                sys.exit(1)

    def createText(self, x, y, width, height, text, paragraphStyle, color, isVerticalAlign) :
        textbox = scribus.createText(x, y, width,height)
        scribus.setText(text, textbox)
        scribus.setTextColor( color, textbox)
        scribus.deselectAll()
        scribus.selectObject(textbox)
        scribus.setParagraphStyle(paragraphStyle, textbox)
        if isVerticalAlign:
            scribus.setTextVerticalAlignment(scribus.ALIGNV_CENTERED,textbox)
        scribus.deselectAll()
        return textbox

    def drawRefWord(self, isCompact, x, y, dataRow) :

        wordLen = len(dataRow[self.indexWord][self.indexWordFormatted])
        tableWidth = wordLen*self.letterCellWidth
        imgMinWidth = 2*self.letterCellWidth
        imgMaxWidth = 3.5*self.letterCellWidth
        maxWordsWidth = self.pageWidth-x-self.marginEnd

        nbWordLines = 3
        if self.mode == 1 :
            nbWordLines = 2
        tableHeight = nbWordLines*self.letterCellHeight
        blockHeight = tableHeight #word into table
        wordPosY = y+tableHeight-self.letterCellHeight

        if isCompact ==False: #word above table
            blockHeight = tableHeight+self.letterCellHeight
            wordPosY = y
            y = y+self.letterCellHeight

        if maxWordsWidth-(tableWidth) < imgMinWidth :
            scribus.messageBox("Error", f"Word {dataRow[self.indexWord][self.indexWord]} is too long")
            sys.exit(1)


        imgWidth = maxWordsWidth-(tableWidth)
        if imgWidth>imgMaxWidth :
            imgWidth=imgMaxWidth

        objectlist=[]
        rect = scribus.createRect(x, y, imgWidth+tableWidth, tableHeight)
        objectlist.append(rect)
        textBlockWidth = imgWidth
        paraphStyle = self.pStyleWordRef
        if isCompact == False :
            textBlockWidth = tableWidth+imgWidth
            paraphStyle = self.pStyleWordRefWidth
        elif wordLen>=10 :
            paraphStyle= self.pStyleWordRefSmall


        textbox = self.createText( x=x,
                                  y=wordPosY,
                                  width=textBlockWidth,
                                  height=self.letterCellHeight,
                                  text=dataRow[self.indexWord][self.indexWord].upper(),
                                  paragraphStyle=paraphStyle,
                                  color=self.defaultColor,
                                  isVerticalAlign=True)
        objectlist.append(textbox)


        if dataRow[self.indexImage]:
            img = scribus.createImage(x+0.2, y+0.2, imgWidth-0.4, blockHeight-self.letterCellHeight-0.4)
            scribus.loadImage(dataRow[self.indexImage], img)
            self.resizeImageFrameObj(img)
            objectlist.append(img)

        letterIdx=0
        xstart = x+imgWidth
        gridRight = xstart+(wordLen+1)*self.letterCellWidth

        # draw ref word grid

        # horizontal line for each mode line + last line: each one is drawn full
        # width instead of one segment per cell, same result with wordLen+1 fewer
        # objects per row (object creation is the expensive part in Scribus)
        for r in range(nbWordLines+1) :
            yl=y+r*self.letterCellHeight
            line = scribus.createLine(xstart, yl, gridRight, yl)
            scribus.setLineColor(self.defaultColor, line)
            objectlist.append(line)

        # vertical lines for each letter + last line
        for l in range(wordLen+1) :
            xl = xstart+l*self.letterCellWidth
            line = scribus.createLine(xl,y,xl,y+tableHeight)
            scribus.setLineColor(self.defaultColor, line)
            objectlist.append(line)
            # draw mode indicators
            if l==0 :
                textbox = self.createText( x=xl,
                                  y=y,
                                  width=self.letterCellWidth,
                                  height=self.letterCellHeight,
                                  text=self.charPencil,
                                  paragraphStyle=self.pStyleLetterSymbols,
                                  color=self.colorIcon,
                                  isVerticalAlign=True)
                objectlist.append(textbox)
                textbox = self.createText( x=xl,
                                  y=y+self.letterCellHeight,
                                  width=self.letterCellWidth,
                                  height=self.letterCellHeight,
                                  text=self.charScissors,
                                  paragraphStyle=self.pStyleLetterSymbols,
                                  color=self.colorIcon,
                                  isVerticalAlign=True)
                objectlist.append(textbox)
                if self.mode>1 :
                    textbox = self.createText( x=xl,
                                  y=y+2*self.letterCellHeight,
                                  width=self.letterCellWidth,
                                  height=self.letterCellHeight,
                                  text=self.charScissors,
                                  paragraphStyle=self.pStyleLetterSymbols,
                                  color=self.colorIcon,
                                  isVerticalAlign=True)
                    objectlist.append(textbox)

        line = scribus.createLine(gridRight,y,gridRight,y+tableHeight)
        scribus.setLineColor(self.defaultColor, line)
        objectlist.append(line)
        scribus.groupObjects(objectlist)
        return blockHeight

    def drawLettersBlock(self, objsList, x, y, nbRows, nbCols, letters, color, paragraphStyle, forceUpper) :
        wordsLen = len(letters)
        for r in range(nbRows) :
            for c in range(nbCols) :

                xi=x+c*self.letterCellWidth
                yi=y+r*self.letterCellHeight
                if r*nbCols+c < wordsLen :
                    newrectangle = scribus.createRect(xi,yi,self.letterCellWidth,self.letterCellHeight)
                    scribus.setLineColor(color, newrectangle)
                    objsList.append(newrectangle)
                    currentLetter = letters[r*nbCols+c]
                    if forceUpper :
                        currentLetter = currentLetter.upper()
                    elif (paragraphStyle == self.pStyleLetterScript) and (self.cFontScript == "Belle Allure GS Gras") and (currentLetter in self.belleAllureSpace) :
                        currentLetter+=" "

                    textbox = self.createText( x=xi,
                                    y=yi,
                                    width=self.letterCellWidth,
                                    height=self.letterCellHeight,
                                    text=currentLetter,
                                    paragraphStyle=paragraphStyle,
                                    color=color,
                                    isVerticalAlign=True)
                    objsList.append(textbox)


    def getBestArrangement(self, y, wordsLetters, N) :
        maxWidthSpace = self.pageWidth - self.marginStart - self.marginEnd
        maxHeightSpaces=self.pageHeight-y- self.marginTop -self.marginBottom

        wordsLen = len(wordsLetters)
        nbCols= wordsLen
        nbRows = 1

        if wordsLen*self.letterCellWidth > maxWidthSpace :
            # search optimal block size
            blocksArrangements = []
            nbCols = math.floor(maxWidthSpace/self.letterCellWidth)
            nbBlocksPerLine = 1
            height = self.letterCellWidth*nbRows
            run = True
            cellSurface = self.letterCellWidth*self.letterCellHeight
            while run :
                nbBlocksPerLine = nbBlocksPerLine+1
                nbCols = math.floor(maxWidthSpace/nbBlocksPerLine/self.letterCellWidth)
                nbRows = max(1,math.ceil(wordsLen/nbCols))

                nbBlocksLines = math.ceil(N/nbBlocksPerLine)
                height = self.letterCellHeight*nbRows*nbBlocksLines

                nbBlocksLinesOnCurrentPage = nbBlocksLines
                if nbBlocksLines*self.letterCellHeight*nbRows > maxHeightSpaces :
                    nbBlocksLinesOnCurrentPage = math.floor(maxHeightSpaces/(nbRows*self.letterCellHeight ))

                blockSurface = nbCols*nbRows*cellSurface
                allBlocksSurface = nbBlocksPerLine*blockSurface*nbBlocksLines
                unUsed = maxWidthSpace * height - allBlocksSurface
                # need to take care about margin if nbBlocksLinesOnCurrentPage != nbBlocksLines

                blocksArrangements.append([nbCols, nbRows, unUsed, height])
                if nbCols == 1:
                    run = False

            blocksArrangements.sort(key=lambda elt: elt[3])

            return blocksArrangements[0]

        else :
            return [nbCols, nbRows, 0]

    # draw letters block for all ref words for a page
    # y: vertical headerOffset
    # label : string containing ref words
    # wordsLetters : array of words letters
    def drawLettersForWords(self, y, label, wordsLetters) :

        maxWidthSpace = self.pageWidth - self.marginStart - self.marginEnd
        yOffset = y
        maxHeightSpaces=self.pageHeight-5

        # add new page if no enought space vertically
        if maxHeightSpaces < yOffset+ self.letterCellHeight :
            #scribus.messageBox("DEBUG", f"add page 2 maxHeightSpaces={maxHeightSpaces} yOffset={yOffset} letterCellHeight={self.letterCellHeight} ")
            scribus.newPage(-1)
            self.currentPage=self.currentPage+1
            scribus.gotoPage(self.currentPage)
            yOffset = 5

        # add ref words text
        textbox = self.createText( x=self.marginStart,
                                  y=yOffset,
                                  width=maxWidthSpace,
                                  height=self.letterCellHeight,
                                  text=label,
                                  paragraphStyle=self.pStyleWordRef,
                                  color=self.defaultColor,
                                  isVerticalAlign=True)

        yOffset+=self.letterCellHeight


        xOffset = self.marginStart
        paragraphStyles = [self.pStyleLetterUpperBig] # array of style for letters, it follows mode
        # 1 : mot sous l'image + tableau ligne écriture, ligne collage capitales
        # 2 : mot sous l'image + tableau ligne écriture, ligne collage capitales et minuscules
        # 3 : mot sous l'image + tableau ligne écriture, ligne collage minuscules et cursif
        nbLinesLetters=1
        hasUpperMode = True
        if self.mode == 2 :
            paragraphStyles = [self.pStyleLetterUpper, self.pStyleLetterLower]
            nbLinesLetters=2
        if self.mode == 3 :
            paragraphStyles = [self.pStyleLetterLower, self.pStyleLetterScript]
            nbLinesLetters=2
            hasUpperMode=False

        # ref words letters should be drawn for each mode and each player
        N = self.nbPlayers * nbLinesLetters

        # change color for player
        colors = [self.defaultColor, self.color1, self.color2, self.color3, self.color4, self.color5]
        colorLen = 6
        currentcolorIdx = 0

        objsList = []

        # try to find a letters arrangement to minimize space wasting => blockArrangement = [nb columns for a letters set, nb rows for a letters set, unused space surface]
        blockArrangement = self.getBestArrangement(yOffset, wordsLetters, N)

        nbBlocksPerLine = math.floor(maxWidthSpace / (blockArrangement[0]*self.letterCellWidth))
        blockHeight = blockArrangement[1]*self.letterCellHeight
        blockWidth =  blockArrangement[0]*self.letterCellWidth
        #scribus.messageBox("DEBUG", f"BestArrangement = {blockArrangement} maxHeightSpaces={maxHeightSpaces} blockHeight={blockHeight} nbBlocksPerLine={nbBlocksPerLine} wordsLetters={wordsLetters}")

        # draw letters blocks one block contains all letters for all modes for a player
        n=1
        for p in range(self.nbPlayers) :
            for m in range(nbLinesLetters) :
                # new page if not enought space for next block of letters
                # scribus.messageBox("DEBUG", f"check new page label={label} maxHeightSpaces={maxHeightSpaces} yOffset={yOffset} blockHeight={blockHeight} test={maxHeightSpaces < yOffset+ blockHeight} n={n} N={N}")
                if maxHeightSpaces < yOffset+ blockHeight :
                    #scribus.messageBox("DEBUG", f"add page 1 label={label} nbBlocksPerLine={nbBlocksPerLine} maxHeightSpaces={maxHeightSpaces} yOffset={yOffset} blockHeight={blockHeight} ")
                    scribus.newPage(-1)
                    self.currentPage=self.currentPage+1
                    scribus.gotoPage(self.currentPage)
                    yOffset = 5
                    xOffset = self.marginStart
                    n=1

                # draw current letters block for player p and mode m
                self.drawLettersBlock(
                    objsList=objsList,
                    x=xOffset,
                    y=yOffset,
                    nbRows=blockArrangement[1],
                    nbCols=blockArrangement[0],
                    letters=wordsLetters,
                    color=colors[currentcolorIdx],
                    paragraphStyle=paragraphStyles[m],
                    forceUpper=(m==0 and hasUpperMode))

                # next block can be drawn on same line block or not
                if (n>=nbBlocksPerLine) or (n == N) :
                    n=1
                    xOffset = self.marginStart
                    yOffset += blockHeight
                else :
                    if p==self.nbPlayers-1 and m==nbLinesLetters-1 : #end of loop, force to start new line block
                        xOffset = self.marginStart
                        yOffset += blockHeight
                    else :
                        xOffset += blockWidth
                        n+=1

                scribus.groupObjects(objsList)
                objsList = []

            # next color for next player except if new line
            #scribus.messageBox("DEBUG", f"next color for next player n={n} nbBlocksPerLine={nbBlocksPerLine}")

            #if n!=1 or nbBlocksPerLine==1 :
            currentcolorIdx+=1
            if currentcolorIdx >= colorLen :
                currentcolorIdx = 0

        return yOffset



    # draw letters pages
    def processLetters(self) :
        currentDataPage = -1

        scribus.progressReset()
        scribus.progressTotal(len(self.csvData ))
        i=0
        wordsAndLetters = []
        letters = []
        label = ""
        sep=""

        # merge all ref words and associated letters for each page
        # wordsAndLetters=["ref word per page", [array of letters for ref words]]
        for data in self.csvData :
            scribus.progressSet(i)
            i+=1

            if currentDataPage==-1:
                currentDataPage = data[self.indexPage]

            if currentDataPage != data[self.indexPage] :
                random.shuffle(letters)
                wordsAndLetters.append([label, letters])
                letters = []
                label = ""
                sep=""
                currentDataPage = data[self.indexPage]

            if data[self.indexWord][self.indexWord].lower() != "imagealbum" :
                label+=sep+data[self.indexWord][self.indexWord]
                sep=" "

                if self.isBZH :
                    for x in data[self.indexWord][self.indexWordFormatted] :
                        if x!= ' ' : # ignore blank
                            letters.append(self._uncheck_bzh(x) )
                else :
                    for x in data[self.indexWord][self.indexWord] :
                        if x!= ' ' : # ignore blank
                            letters.append(x )

        random.shuffle(letters)
        wordsAndLetters.append([label, letters])
        scribus.progressReset()

        scribus.newPage(-1)
        self.currentPage=self.currentPage+1
        scribus.gotoPage(self.currentPage)

        yOffset = 5

        scribus.progressReset()
        scribus.progressTotal(len(wordsAndLetters ))
        i=0
        # draw letters blocks for each page
        for word in wordsAndLetters :
            scribus.progressSet(i)
            i+=1
            yOffset = self.drawLettersForWords(yOffset, word[0], word[1])
        scribus.progressReset()


    # load image album in page model
    def loadImageAlbum(self) :
        if self.imageAlbumPath != "" :
            scribus.editMasterPage(self.masterPage)

            scribus.selectObject("ImageAlbum")
            imageAlbum = scribus.getSelectedObject(0)
            scribus.deselectAll()
            if imageAlbum == None :
                scribus.closeMasterPage()
                scribus.messageBox('Error', "Objet ImageAlbum non trouvé")
                sys.exit(1)
            scribus.loadImage(self.imageAlbumPath, "ImageAlbum")
            self.resizeImageFrameObj("ImageAlbum")
            x, y = scribus.getPosition("ImageAlbum")
            w, h =scribus.getSize("ImageAlbum")
            self.headerOffset=y+h
            scribus.closeMasterPage()
            scribus.gotoPage(1)

    # load image album in page model
    def getImageAlbumInfo(self) :
        scribus.editMasterPage(self.masterPage)
        scribus.selectObject("ImageAlbum")
        imageAlbum = scribus.getSelectedObject(0)
        scribus.deselectAll()
        if imageAlbum == None :
            scribus.closeMasterPage()
            scribus.messageBox('Error', "Objet ImageAlbum non trouvé")
            sys.exit(1)
        scribus.loadImage(self.imageAlbumPath, "ImageAlbum")
        self.resizeImageFrameObj("ImageAlbum")
        self.imageAlbumPosition = scribus.getPosition("ImageAlbum")
        self.imageAlbumSize =scribus.getSize("ImageAlbum")
        self.headerOffset=self.imageAlbumPosition[1]+self.imageAlbumSize[1]
        scribus.closeMasterPage()
        scribus.gotoPage(1)

    def createPageImageAlbum(self, imageFile) :
        img = scribus.createImage(self.imageAlbumPosition[0], self.imageAlbumPosition[1], self.imageAlbumSize[0], self.imageAlbumSize[1])
        scribus.loadImage(imageFile, img)
        self.resizeImageFrameObj(img)

    #draw ref words pages
    def processWords(self) :

        resp=scribus.messageBox("Image album", "Choisir une image d'album unique ?",     icon=scribus.ICON_NONE, button1=scribus.BUTTON_YES,     button2=scribus.BUTTON_NO)
        if resp==scribus.BUTTON_YES :
            self.imageAlbumPath =  scribus.fileDialog("Open album image file", "*.jpg *.jpeg *.png *.webp")
            self.loadImageAlbum()
        else :
            self.imageAlbumPath = ""
            self.getImageAlbumInfo()

        self.mode = int(scribus.valueDialog('Selection du mode','1 = collage capitales\n2 = collage capitales et minuscules\n3 = collage minuscules et cursif','0'))
        self.nbPlayers = int(scribus.valueDialog("Selection du nombre d'élèves",'Saisir un nombre > 0','0'))
        if self.nbPlayers <=0 :
            scribus.messageBox('Error', "Nombre d'élèves invalide")
            sys.exit(1)

        if self.mode==1 :
            self.letterCellHeight = self.letterCellHeightBig
        else :
            self.letterCellHeight = self.letterCellHeightNormal
        perPageDataList = []
        currentPageDataList = []
        currentDataPage = -1

        scribus.progressReset()
        scribus.progressTotal(len(self.csvData ))
        i=0
        # group data per page
        for data in self.csvData :
            scribus.progressSet(i)
            i+=1
            if currentDataPage==-1:
                currentDataPage = data[self.indexPage]

            if currentDataPage != data[self.indexPage] :
                   perPageDataList.append(currentPageDataList)
                   currentPageDataList = []
                   currentDataPage = data[self.indexPage]

            currentPageDataList.append(data)
        scribus.progressReset()
        perPageDataList.append(currentPageDataList)
        perPageDataList.sort(key=lambda element: int(element[0][self.indexPage]))

        scribus.progressReset()
        scribus.progressTotal(len(perPageDataList ))
        i=0
        maxI = len(perPageDataList)
        # draw ref words per page
        for perPageData in perPageDataList :
            scribus.progressSet(i)
            i+=1
            hSpace = 10 # space between ref word
            y=self.headerOffset
            albumImage = None
            for data in perPageData :
                if data[self.indexWord][self.indexWord].lower()=="imagealbum" :
                    albumImage = data[self.indexImage]
                    perPageData.remove(data)
                    break

            if len(perPageData) > 2 :
                hSpace = 3
            yOffset=hSpace
            blockHeight=0
            if self.imageAlbumPath == ""  and albumImage != None :
                self.createPageImageAlbum(albumImage)

            for data in perPageData :
                blockHeight=self.drawRefWord(hSpace == 3, self.marginStart, y+yOffset, data)
                yOffset += blockHeight+hSpace
            if i < maxI :
                scribus.newPage(-1, self.masterPage)
                self.currentPage=self.currentPage+1
                scribus.gotoPage(self.currentPage)
        scribus.progressReset()

    def processData(self) :
        self.processWords()
        self.processLetters()


if scribus.haveDoc():

    letters = Letters()

    action = scribus.valueDialog('Create or select CSV file ?','0 = create\n1 = select','0')

    if action=='0' :
        csvCreator = CsvCreator()
        csvCreator.createCsvFile( letters.headers)
    else :
        pageunits = scribus.getUnit()
        scribus.setUnit(scribus.UNIT_MILLIMETERS)
        # batch mode: disable the canvas refresh that happens after every object created
        # and refresh once in the finally clause below (scripter API recommendation)
        scribus.setRedraw(False)
        try:
            letters.loadCsvDataFile()
            letters.processData()
        finally:
            scribus.docChanged(1)
            scribus.setRedraw(True)
            scribus.redrawAll()
            scribus.setUnit(pageunits)
else:
    scribus.messageBox('Error', 'No document open')
    sys.exit(1)


